from flask import Flask, render_template, request, redirect, url_for, session
from pymongo import MongoClient
from bson.objectid import ObjectId
from flask_mail import Mail, Message
from itsdangerous import URLSafeTimedSerializer




app = Flask(__name__)
app.secret_key = "your_secret_key"

# Secret token serializer
s = URLSafeTimedSerializer(app.secret_key)

# ----------------------------
# Flask-Mail Configuration
# ----------------------------
app.config["MAIL_SERVER"] = "smtp.gmail.com"
app.config["MAIL_PORT"] = 587
app.config["MAIL_USE_TLS"] = True
app.config["MAIL_USERNAME"] = "rameshnaidupolisetti999@gmail.com"
app.config["MAIL_PASSWORD"] = "beusocrtyhvpyszn"
app.config["MAIL_DEFAULT_SENDER"] = "rameshnaidupolisetti999@gmail.com"

mail = Mail(app)

# ----------------------------
# MongoDB Configuration
# ----------------------------
client = MongoClient("mongodb://localhost:27017/")
db = client["workshop_db"]
users_collection = db["users"]
services_collection = db["services"]
appointments_collection = db["appointments"]
spare_parts_collection = db["spare_parts"]
payments_collection = db["payments"]


# Default services
default_services = [
    {"name": "Oil Change", "description": "Complete engine oil change with premium oil.", "price": 1500},
    {"name": "Brake Inspection", "description": "Thorough checkup of brake pads and fluid.", "price": 800},
    {"name": "Tire Alignment", "description": "Ensure smooth driving with proper wheel alignment.", "price": 1200},
    {"name": "Battery Check", "description": "Inspect and test battery health.", "price": 1000},
    {"name": "AC Repair", "description": "Air conditioning maintenance and gas refill.", "price": 1800}
]

if services_collection.count_documents({}) == 0:
    services_collection.insert_many(default_services)

# Default spare parts
default_parts = [
    {"part_name": "Oil Filter", "quantity": 10, "price": 250},
    {"part_name": "Brake Pad", "quantity": 5, "price": 400},
    {"part_name": "Battery", "quantity": 2, "price": 3000},
    {"part_name": "Coolant", "quantity": 15, "price": 150}
]

if spare_parts_collection.count_documents({}) == 0:
    spare_parts_collection.insert_many(default_parts)

# ----------------------------
# Auth & Home
# ----------------------------

@app.route("/")
def home():
    if "user" in session:
        return redirect(url_for("dashboard"))
    return render_template("login.html")

@app.route("/login", methods=["POST"])
def login():
    email = request.form.get("email")
    password = request.form.get("password")
    user = users_collection.find_one({"email": email, "password": password})
    
    if user:
        session["user"] = email
        session["role"] = user.get("role", "customer")
        return redirect(url_for("dashboard"))
    
    return "Invalid credentials, try again."

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name")
        email = request.form.get("email")
        password = request.form.get("password")
        confirm_password = request.form.get("confirm_password")

        if not name or not email or not password or not confirm_password:
            return render_template("register.html", error="All fields are required.")
        if password != confirm_password:
            return render_template("register.html", error="Passwords do not match.")
        if users_collection.find_one({"email": email}):
            return render_template("already_registered.html")


        role = request.form.get("role")
        users_collection.insert_one({
            "name": name,
            "email": email,
            "password": password,
            "role": role
        })

        session["user"] = email
        session["role"] = "customer"
        return redirect(url_for("dashboard"))

    return render_template("register.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))

# ----------------------------
# Dashboard & Appointments
# ----------------------------

@app.route("/dashboard")
def dashboard():
    if "user" not in session:
        return redirect(url_for("home"))

    user_email = session["user"]
    user_appointments = list(appointments_collection.find({"email": user_email}))
    return render_template("dashboard.html", user_email=user_email, appointments=user_appointments)

@app.route("/appointments")
def appointments():
    if "user" not in session:
        return redirect(url_for("home"))

    user_email = session["user"]
    user_role = session.get("role")

    # 🧠 Logic: customers see their own, employees see all
    if user_role == "customer":
        user_appointments = list(appointments_collection.find({"email": user_email}))
    else:
        user_appointments = list(appointments_collection.find())

    # 🔁 Attach service names and who booked it
    for appointment in user_appointments:
        if "service_id" in appointment:
            appointment["service_id"] = str(appointment["service_id"])
            service = services_collection.find_one({"_id": ObjectId(appointment["service_id"])})
            appointment["service_name"] = service["name"] if service else "Unknown Service"
        else:
            appointment["service_name"] = "Unknown Service"

        # Convert ObjectId to string for rendering
        appointment["_id"] = str(appointment["_id"])

        # Default to 'Self' if customer booked their own
        appointment["booked_by"] = appointment.get("booked_by", "Self")

    return render_template("appointments.html", appointments=user_appointments)



@app.route("/add_appointment", methods=["POST"])
def add_appointment():
    try:
        name = request.form["name"]
        email = request.form["email"]
        vehicle = request.form.get("vehicle", "Unknown")
        date = request.form["date"]
        time = request.form["time"]
        service_id = request.form["service_id"]
        service_id = ObjectId(service_id)

        service = services_collection.find_one({"_id": service_id})
        if not service:
            return "Service not found", 404

        appointments_collection.insert_one({
            "name": name,
            "email": email,
            "vehicle": vehicle,
            "date": date,
            "time": time,
            "service_id": service_id,
            "status": "Pending",
            "booked_by": session.get("user")  # track who booked it
        })


        msg = Message("Appointment Confirmation", recipients=[email])
        msg.body = f"""Hi {name},

Your appointment for {service['name']} has been booked on {date} at {time}.

Vehicle: {vehicle}

Thank you for using our workshop!
"""
        mail.send(msg)
        return redirect(url_for("appointments"))
    except Exception as e:
        return f"Error: {str(e)}", 400

@app.route("/delete_appointment/<id>")
def delete_appointment(id):
    if "user" not in session:
        return redirect(url_for("home"))

    appointments_collection.delete_one({"_id": ObjectId(id)})
    return redirect(url_for("appointments"))

@app.route("/update_status/<id>", methods=["POST"])
def update_status(id):
    if "user" not in session or session.get("role") != "mechanic":
        return "Unauthorized access", 403

    new_status = request.form.get("status")
    appointments_collection.update_one(
        {"_id": ObjectId(id)},
        {"$set": {"status": new_status}}
    )
    return redirect(url_for("appointments"))

@app.route("/services")
def services():
    services_list = list(services_collection.find())
    return render_template("services.html", services=services_list)

@app.route("/book_appointment/<service_id>")
def book_appointment(service_id):
    if "user" not in session:
        return redirect(url_for("login"))
    service = services_collection.find_one({"_id": ObjectId(service_id)})
    if not service:
        return "Service not found", 404
    return render_template("book_appointment.html", service=service)

# ----------------------------
# Spare Parts Inventory System
# ----------------------------

@app.route("/inventory")
def inventory():
    if "user" not in session or session.get("role") != "mechanic":
        return redirect(url_for("unauthorized"))
    spare_parts = list(spare_parts_collection.find())
    return render_template("inventory.html", spare_parts=spare_parts)


@app.route("/deduct_part/<part_id>", methods=["POST"])
def deduct_part(part_id):
    if "user" not in session or session.get("role") != "mechanic":
        return redirect(url_for("unauthorized"))

    part = spare_parts_collection.find_one({"_id": ObjectId(part_id)})
    if part and part["quantity"] > 0:
        spare_parts_collection.update_one(
            {"_id": ObjectId(part_id)},
            {"$inc": {"quantity": -1}}
        )
    return redirect(url_for("inventory"))


@app.route("/add_part", methods=["GET", "POST"])
def add_part():
    if "user" not in session or session.get("role") != "mechanic":
        return redirect(url_for("unauthorized"))

    if request.method == "POST":
        part_name = request.form["part_name"]
        quantity = int(request.form["quantity"])
        price = float(request.form["price"])

        spare_parts_collection.insert_one({
            "part_name": part_name,
            "quantity": quantity,
            "price": price
        })
        return redirect(url_for("inventory"))

    return render_template("add_part.html")


@app.route("/edit_part/<part_id>", methods=["GET", "POST"])
def edit_part(part_id):
    if "user" not in session or session.get("role") != "mechanic":
        return redirect(url_for("unauthorized"))

    part = spare_parts_collection.find_one({"_id": ObjectId(part_id)})
    if request.method == "POST":
        spare_parts_collection.update_one(
            {"_id": ObjectId(part_id)},
            {"$set": {
                "part_name": request.form["part_name"],
                "quantity": int(request.form["quantity"]),
                "price": float(request.form["price"])
            }}
        )
        return redirect(url_for("inventory"))

    return render_template("edit_part.html", part=part)


# ... [all your previous code remains unchanged above this point] ...

@app.route("/delete_part/<part_id>")
def delete_part(part_id):
    if "user" not in session or session.get("role") != "mechanic":
        return redirect(url_for("unauthorized"))

    spare_parts_collection.delete_one({"_id": ObjectId(part_id)})
    return redirect(url_for("inventory"))


# ----------------------------
# Feedback Submission
# ----------------------------

@app.route("/feedback", methods=["GET", "POST"])
def feedback():
    if "user" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":
        rating = int(request.form["rating"])
        comment = request.form["comment"]
        user_email = session["user"]

        # Save to MongoDB
        db.feedback.insert_one({
            "user": user_email,
            "rating": rating,
            "comment": comment
        })

        # Send email to admin
        admin_email = "rameshnaidupolisetti999@gmail.com"  
    
        msg = Message("🚗 New Workshop Feedback Submitted", recipients=[admin_email])
        msg.body = f"""
New feedback has been submitted by: {user_email}

Rating: {rating}/5
Comments: {comment}

View in your admin panel or database.
"""
        mail.send(msg)

        return render_template("feedback.html", success=True)

    return render_template("feedback.html")



# ----------------------------
# Forgot/Reset Password
# ----------------------------

@app.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    if request.method == "POST":
        email = request.form["email"]
        user = users_collection.find_one({"email": email})
        if user:
            token = s.dumps(email, salt="email-reset")
            link = url_for("reset_password", token=token, _external=True)
            msg = Message("Reset Your Password", recipients=[email])
            msg.body = f"Hi,\n\nClick here to reset your password:\n{link}\n\nIf you didn't request this, ignore the email."
            mail.send(msg)

        return render_template("forgot_password.html", message="If the email exists, a reset link has been sent.")
    return render_template("forgot_password.html")


@app.route("/reset-password/<token>", methods=["GET", "POST"])
def reset_password(token):
    try:
        email = s.loads(token, salt="email-reset", max_age=600)
    except:
        return "The reset link is invalid or has expired."

    if request.method == "POST":
        new_password = request.form["password"]
        users_collection.update_one({"email": email}, {"$set": {"password": new_password}})
        return redirect(url_for("home"))

    return render_template("reset_password.html", token=token)


@app.route("/login")
def login_select():
    return render_template("login.html")  # your role chooser page


@app.route("/login/customer", methods=["GET", "POST"])
def customer_login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]
        user = users_collection.find_one({"email": email, "password": password, "role": "customer"})
        if user:
            session["user"] = email
            session["role"] = "customer"
            return redirect(url_for("dashboard"))
        return "Invalid customer credentials"
    return render_template("customer_login.html")

@app.route("/login/employee", methods=["GET", "POST"])
def employee_login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]
        user = users_collection.find_one({"email": email, "password": password, "role": {"$ne": "customer"}})
        if user:
            session["user"] = email
            session["role"] = user["role"]
            return redirect(url_for("dashboard"))
        return "Invalid employee credentials"
    return render_template("employee_login.html")

@app.route("/unauthorized")
def unauthorized():
    return render_template("unauthorized.html")

@app.route("/make_payment/<appointment_id>", methods=["GET", "POST"])
def make_payment(appointment_id):
    if "user" not in session:
        return redirect(url_for("login"))

    appointment = appointments_collection.find_one({"_id": ObjectId(appointment_id)})
    service = services_collection.find_one({"_id": ObjectId(appointment["service_id"])})

    if request.method == "POST":
        # 🟡 Store customer email using 'email' field to match payment history filter
        payment_data = {
            "appointment_id": appointment_id,
            "email": session["user"],  # ✅ changed from 'user' to 'email'
            "service_name": service["name"],
            "amount": service["price"],
            "payment_method": request.form["payment_method"],
            "date": request.form["date"],
        }

        db.payments.insert_one(payment_data)

        return render_template("payment_success.html", service=service, amount=service["price"])   
    return render_template("make_payment.html", appointment=appointment, service=service)

# @app.route("/invoice/<payment_id>/pdf")
# def download_invoice_pdf(payment_id):
#     if "user" not in session:
#         return redirect(url_for("login"))

#     payment = payments_collection.find_one({"_id": ObjectId(payment_id)})
#     if not payment:
#         return "Invoice not found", 404

#     rendered = render_template("invoice_pdf_template.html", payment=payment)
#     pdf = BytesIO()
#     pisa.CreatePDF(BytesIO(rendered.encode("utf-8")), dest=pdf)

#     response = make_response(pdf.getvalue())
#     response.headers["Content-Type"] = "application/pdf"
#     response.headers["Content-Disposition"] = f"attachment; filename=invoice_{payment_id}.pdf"
#     return response




@app.route("/invoice/<payment_id>")
def invoice(payment_id):
    if "user" not in session:
        return redirect(url_for("login"))

    payment = payments_collection.find_one({"_id": ObjectId(payment_id)})
    if not payment:
        return "Invoice not found", 404

    return render_template("invoice.html", payment=payment)


from flask import make_response
from xhtml2pdf import pisa
from io import BytesIO

@app.route("/invoice/<payment_id>/pdf")
def download_invoice_pdf(payment_id):
    if "user" not in session:
        return redirect(url_for("login"))

    payment = payments_collection.find_one({"_id": ObjectId(payment_id)})
    if not payment:
        return "Invoice not found", 404

    rendered = render_template("invoice_pdf_template.html", payment=payment)
    pdf = BytesIO()
    pisa.CreatePDF(BytesIO(rendered.encode("utf-8")), dest=pdf)

    response = make_response(pdf.getvalue())
    response.headers["Content-Type"] = "application/pdf"
    response.headers["Content-Disposition"] = f"attachment; filename=invoice_{payment_id}.pdf"
    return response

@app.route("/service-history")
def service_history():
    if "user" not in session:
        return redirect(url_for("login"))

    user_email = session["user"]

    # Get only completed appointments for the user
    appointments = list(appointments_collection.find({
        "email": user_email,
        "status": "Completed"
    }))

    # Fetch service names for each appointment
    for a in appointments:
        if "service_id" in a:
            service = services_collection.find_one({"_id": ObjectId(a["service_id"])})
            a["service_name"] = service["name"] if service else "Unknown"
        else:
            a["service_name"] = "Unknown"

    return render_template("service_history.html", completed_appointments=appointments)


@app.route("/view-payments")
def view_payments():
    if "user" not in session:
        return redirect(url_for("login"))

    user_email = session["user"]
    user_role = session.get("role")

    if user_role == "customer":
        payments = list(db.payments.find({"email": user_email}))  # Filter only their payments
    else:
        payments = list(db.payments.find())  # Admins/employees see all

    return render_template("view_payments.html", payments=payments)


@app.route("/contact_support")
def contact_support():
    return render_template("contact_support.html")

@app.route("/assigned_tasks")
def assigned_tasks():
    return render_template("assigned_tasks.html")

@app.route("/parts_log")
def parts_log():
    return render_template("parts_log.html")



# ----------------------------
# Run App
# ----------------------------

if __name__ == "__main__":
    app.run(debug=True)
