from flask import Flask, render_template, jsonify, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy import Integer, String, Boolean, func, text
import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv

load_dotenv()
app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY")

# CREATE DB
class Base(DeclarativeBase):
    pass
# Connect to Database
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(BASE_DIR, 'cafes.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(model_class=Base)
db.init_app(app)

# Cafe TABLE Configuration
class Cafe(db.Model):
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(250), unique=True, nullable=False)
    map_url: Mapped[str] = mapped_column(String(500), nullable=False)
    img_url: Mapped[str] = mapped_column(String(500), nullable=False)
    location: Mapped[str] = mapped_column(String(250), nullable=False)
    seats: Mapped[str] = mapped_column(String(250), nullable=False)
    has_toilet: Mapped[bool] = mapped_column(Boolean, nullable=False)
    has_wifi: Mapped[bool] = mapped_column(Boolean, nullable=False)
    has_sockets: Mapped[bool] = mapped_column(Boolean, nullable=False)
    can_take_calls: Mapped[bool] = mapped_column(Boolean, nullable=False)
    coffee_price: Mapped[str] = mapped_column(String(250), nullable=True)
    approved: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    def to_dict(self):
        return {column.name: getattr(self, column.name) for column in self.__table__.columns}


with app.app_context():
    db.create_all()

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/all", methods=["GET"])
def all_cafes():
    all_cafes = db.session.execute(
        db.select(Cafe).where(Cafe.approved == True).order_by(Cafe.id)
    ).scalars().all()
    cafes_list = [cafe.to_dict() for cafe in all_cafes]
    return jsonify(cafes_list)


@app.route("/search")
def search():
    location = request.args.get("loc", "").strip().lower()
    cafes = db.session.execute(
        db.select(Cafe).where(
            func.lower(Cafe.location).contains(location),
            Cafe.approved == True
        )
    ).scalars().all()
    return render_template("index.html", cafes=cafes, searched_city=location)

@app.route("/add-coffee")
def add_coffee_page():
    return render_template("left-sidebar.html")
@app.route("/add", methods=["POST"])
def add_cafe():
    def str_to_bool(value: str) -> bool:
        return value == "True"

    cafe_to_add = Cafe(
        name=request.form.get("name"),
        map_url=request.form.get("map_url"),
        img_url=request.form.get("img_url"),
        location=request.form.get("location"),
        seats=request.form.get("seats"),
        has_toilet=str_to_bool(request.form.get("has_toilet")),
        has_wifi=str_to_bool(request.form.get("has_wifi")),
        has_sockets=str_to_bool(request.form.get("has_sockets")),
        can_take_calls=str_to_bool(request.form.get("can_take_calls")),
        coffee_price=request.form.get("coffee_price"),
        approved=False

    )

    db.session.add(cafe_to_add)
    db.session.commit()

    # Retorna a mesma página com mensagem de sucesso
    return render_template(
        "left-sidebar.html",
        success_message="Thank you for your contribution! It will be reviewed by our team."
    )

@app.route("/send-message", methods=["POST"])
def send_message():
    name = request.form.get("name")
    email = request.form.get("email")
    message_body = request.form.get("message")

    sender_email = os.environ.get("EMAIL_USER")
    receiver_email = os.environ.get("EMAIL_USER")
    password = os.environ.get("EMAIL_PASS")

    # Cria o email
    msg = MIMEMultipart()
    msg["From"] = sender_email
    msg["To"] = receiver_email
    msg["Subject"] = f"New contact from {name}"

    body = f"Name: {name}\nEmail: {email}\n\nMessage:\n{message_body}"
    msg.attach(MIMEText(body, "plain"))

    try:
        with smtplib.SMTP("smtp.gmail.com", 587) as server:
            server.starttls()
            server.login(sender_email, password)
            server.send_message(msg)

        success = "Thank you! Your message has been sent."
    except Exception as e:
        print("Error sending email:", e)
        success = "Sorry, there was a problem sending your message."
    flash("Thank you! Your message has been sent.", "success")

    # Retorna à página com mensagem
    return render_template("index.html", success_message=success)


if __name__ == '__main__':
    app.run(debug=True)
