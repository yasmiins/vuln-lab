from flask import Flask, request, session, redirect, url_for, render_template, g
from markupsafe import Markup
from sqlite3 import IntegrityError
# Aliased to avoid collision with the local get_db() defined below
from database import get_db as _connect, init_db

app = Flask(__name__)

# Intentional auth flaw: weak hardcoded secret key
app.secret_key = "secret"

# Called at import time so the DB is initialized under any WSGI server, not just `python app.py`
init_db()


@app.teardown_appcontext
def close_db(_error):
    if hasattr(g, "db"):
        g.db.close()


def get_db():
    if not hasattr(g, "db"):
        g.db = _connect()
    return g.db


# ------------------------------------------------------------------ #
#  Auth
# ------------------------------------------------------------------ #

@app.route("/register", methods=["GET", "POST"])
def register():
    error = None
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        email = request.form["email"]

        db = get_db()
        try:
            # Intentional auth flaw: password stored in plaintext
            db.execute(
                "INSERT INTO users (username, password, email) VALUES (?, ?, ?)",
                (username, password, email),
            )
            db.commit()
            return redirect(url_for("login"))
        except IntegrityError:
            error = "Username already taken."

    return render_template("register.html", error=error)


@app.route("/login", methods=["GET", "POST"])
def login():
    # Intentional auth flaw: no rate limiting on login attempts
    error = None
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        db = get_db()
        # Intentional auth flaw: password compared in plaintext
        user = db.execute(
            "SELECT * FROM users WHERE username = ? AND password = ?",
            (username, password),
        ).fetchone()

        if user:
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            return redirect(url_for("index"))
        else:
            error = "Invalid credentials."

    return render_template("login.html", error=error)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))


# ------------------------------------------------------------------ #
#  Posts
# ------------------------------------------------------------------ #

@app.route("/")
def index():
    db = get_db()
    posts = db.execute(
        """
        SELECT posts.id, posts.title, posts.content, posts.created_at,
               posts.author_id, users.username
        FROM posts
        JOIN users ON posts.author_id = users.id
        ORDER BY posts.created_at DESC
        """
    ).fetchall()
    return render_template("index.html", posts=posts)


@app.route("/post/<int:post_id>")
def view_post(post_id):
    db = get_db()
    post = db.execute(
        """
        SELECT posts.id, posts.title, posts.content, posts.created_at,
               users.username, users.id as author_id
        FROM posts
        JOIN users ON posts.author_id = users.id
        WHERE posts.id = ?
        """,
        (post_id,),
    ).fetchone()

    if not post:
        return "Post not found", 404

    # Intentional XSS: content rendered without escaping
    safe_content = Markup(post["content"])
    return render_template("post.html", post=post, safe_content=safe_content)


@app.route("/new-post", methods=["GET", "POST"])
def new_post():
    if "user_id" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":
        title = request.form["title"]
        content = request.form["content"]
        db = get_db()
        db.execute(
            "INSERT INTO posts (title, content, author_id) VALUES (?, ?, ?)",
            (title, content, session["user_id"]),
        )
        db.commit()
        return redirect(url_for("index"))

    return render_template("new_post.html")


# ------------------------------------------------------------------ #
#  Search — SQL Injection
# ------------------------------------------------------------------ #

@app.route("/search")
def search():
    query = request.args.get("q", "")
    results = []
    error = None

    if query:
        db = get_db()
        try:
            # Intentional SQLi: user input inserted directly into query string
            raw_sql = f"SELECT posts.id, posts.title, posts.content, users.username FROM posts JOIN users ON posts.author_id = users.id WHERE posts.title LIKE '%{query}%' OR posts.content LIKE '%{query}%'"
            results = db.execute(raw_sql).fetchall()
        except Exception as e:
            # Intentional info disclosure: raw database error exposed to user
            error = str(e)

    return render_template("search.html", results=results, query=query, error=error)


# ------------------------------------------------------------------ #
#  Profiles — IDOR
# ------------------------------------------------------------------ #

@app.route("/user/<int:user_id>")
def profile(user_id):
    db = get_db()

    # Intentional IDOR: no check that the requester owns this profile
    # Any user (or unauthenticated visitor) can view any user's data
    user = db.execute(
        "SELECT id, username, email, bio, role FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()

    if not user:
        return "User not found", 404

    posts = db.execute(
        "SELECT id, title, created_at FROM posts WHERE author_id = ? ORDER BY created_at DESC",
        (user_id,),
    ).fetchall()

    return render_template("profile.html", user=user, posts=posts)


# ------------------------------------------------------------------ #

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)