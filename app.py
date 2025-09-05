from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.sql import func
from flask_bcrypt import Bcrypt

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///project.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SECRET_KEY"] = "your_secret_key_here"

db = SQLAlchemy(app)
bcrypt = Bcrypt(app)

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(128), nullable=False)

    def check_password(self, password):
        return bcrypt.check_password_hash(self.password, password)

class Note(db.Model):
    sno = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    content = db.Column(db.Text, nullable=False)
    date = db.Column(db.DateTime(timezone=True), default=func.now())
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)

@app.route("/about")
def about():
    return render_template("about.html")

@app.route("/", methods=["GET", "POST"])
@app.route("/home", methods=["GET", "POST"])
def home():
    if "user_id" not in session:
        return redirect(url_for("about"))

    user_id = session["user_id"]

    if request.method == "POST":
        title = request.form.get("Title")
        content = request.form.get("Content")

        if not title or not content:
            flash("Enter a title and content!", "danger")
            return redirect(url_for("home"))

        new_note = Note(title=title, content=content, user_id=user_id)
        db.session.add(new_note)
        db.session.commit()

        flash("Note added!", "success")
        return redirect(url_for("home"))

    notes = Note.query.filter_by(user_id=user_id).all()
    return render_template("index.html", allnote=notes, username=session.get("username"))

@app.route("/note/<int:sno>")
def view_note(sno):
    if "user_id" not in session:
        return redirect(url_for("login"))

    note = Note.query.get_or_404(sno)
    if note.user_id != session["user_id"]:
        flash("Access Denied", "danger")
        return redirect(url_for("home"))

    return render_template("view.html", note=note)

@app.route("/note/edit/<int:sno>", methods=["GET", "POST"])
def edit_note(sno):
    if "user_id" not in session:
        return redirect(url_for("login"))

    note = Note.query.get_or_404(sno)
    if note.user_id != session["user_id"]:
        flash("Access Denied", "danger")
        return redirect(url_for("home"))

    if request.method == "POST":
        note.title = request.form["title"]
        note.content = request.form["content"]
        db.session.commit()
        flash("Note updated!", "success")
        return redirect(url_for("home"))

    return render_template("edit_note.html", note=note)

@app.route("/note/delete/<int:sno>", methods=["POST"])
def delete_note(sno):
    if "user_id" not in session:
        return redirect(url_for("login"))

    note = Note.query.get_or_404(sno)
    if note.user_id != session["user_id"]:
        flash("Access Denied", "danger")
        return redirect(url_for("home"))

    db.session.delete(note)
    db.session.commit()
    flash("Note deleted", "info")
    return redirect(url_for("home"))

@app.route("/register", methods=["GET", "POST"])
def register():
    if "user_id" in session:
        return redirect(url_for("home"))

    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        confirm_password = request.form["confirm_password"]

        if password != confirm_password:
            flash("Passwords do not match", "danger")
            return redirect(url_for("register"))

        if User.query.filter_by(username=username).first():
            flash("Username already taken", "warning")
            return redirect(url_for("register"))

        hashed_pw = bcrypt.generate_password_hash(password).decode("utf-8")
        user = User(username=username, password=hashed_pw)
        db.session.add(user)
        db.session.commit()

        flash("Registered! Login now.", "success")
        return redirect(url_for("login"))

    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("home"))

    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            session["user_id"] = user.id
            session["username"] = user.username
            flash("Login successful", "success")
            return redirect(url_for("home"))
        flash("Invalid credentials", "danger")

    return render_template("login.html")

@app.route("/logout")
def logout():
    session.pop("user_id", None)
    session.pop("username", None)
    flash("Logged out", "info")
    return redirect(url_for("login"))

if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)
