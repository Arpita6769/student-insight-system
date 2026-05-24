from flask import Flask, render_template, request , redirect , session
import pickle
import pandas as pd
import os
import random
import smtplib
from dotenv import load_dotenv
from email.mime.text import MIMEText

load_dotenv()

app = Flask(__name__)

app.secret_key = "student_dashboard_secret"

performance_model = pickle.load(
    open("performance_model.pkl", "rb")
)

burnout_model = pickle.load(
    open("burnout_model.pkl", "rb")
)

model_columns = pickle.load(
    open("model_columns.pkl", "rb")
)

def generate_recommendations(student):
    recommendations = []

    if student["study_hours"]<3:
        recommendations.append("Try increasing daily study hours.")

    if student["screen_time"]>4:
        recommendations.append("High screen time leads to lack of concentration and creates distraction")

    if student["sleep_hours"]<6:
        recommendations.append("Sleep routine maybe affecting productivity and health")

    if student["study_consistency"]<3:
        recommendations.append("Consistency is low. Try building a daily study routine")

    if student["exercise_minutes"]<15:
        recommendations.append("Physical activity may help improve focus and mood")

    if student["stress_level"]>7:
        recommendations.append("High stress detected. Consider breaks and relaxation")

    return recommendations

@app.route("/register", methods=["GET", "POST"])

def register():

    if request.method == "POST":

        full_name = request.form["full_name"]

        email = request.form["email"]

        username = request.form["username"]

        password = request.form["password"]

        users_file = "users.csv"

        users_df = pd.read_csv(users_file)

        existing_user = users_df[
            users_df["username"] == username
        ]

        if not existing_user.empty:

            return "Username already exists"

        new_user = pd.DataFrame([{

            "full_name": full_name,

            "email" : email , 

            "username": username,

            "password": password

        }])

        updated_users = pd.concat(
            [users_df, new_user],
            ignore_index=True
        )

        updated_users.to_csv(
            users_file,
            index=False
        )

        return redirect("/")

    return render_template(
        "register.html"
    )




@app.route("/", methods=["GET", "POST"])

def login():

    if request.method == "POST":

        username = request.form["username"]

        password = request.form["password"]

        users_df = pd.read_csv(
            "users.csv"
        )

        matched_user = users_df[

            (users_df["username"] == username)

            &

            (users_df["password"] == password)

        ]

        if not matched_user.empty:

            session["username"] = username

            return redirect("/dashboard")

        else:

            return "Invalid credentials"

    return render_template(
        "login.html"
    )



@app.route("/dashboard")

def dashboard():

    if "username" not in session:

        return redirect("/")

    username = session["username"]

    try:
        logs = pd.read_csv(
        "student_logs.csv"
    )

    except pd.errors.EmptyDataError:

        logs = pd.DataFrame()

    if logs.empty:

        return render_template(
        "result.html",
        no_data=True
    )

    student_history = logs[
    logs["username"] == username
]
    student_history = student_history.sort_values(
    by="date"
)
    if student_history.empty:

        return render_template(
            "result.html",
            no_data=True
        )
    avg_study_hours = student_history[
        "study_hours"
    ].mean()

    avg_sleep_hours = student_history[
        "sleep_hours"
    ].mean()

    avg_screen_time = student_history[
        "screen_time"
    ].mean()

    avg_stress_level = student_history[
        "stress_level"
    ].mean()

    total_days_logged = len(student_history)

    consistency_score = min(
    total_days_logged / 30 * 10,
    10
    )

    input_data = {
            "study_hours": avg_study_hours,
            "revision_hours": 2,
            "assignment_completion": 80,
            "attendance_percentage": 85,
            "sleep_hours": avg_sleep_hours,
            "screen_time": avg_screen_time,
            "exercise_minutes": 30,
            "stress_level": avg_stress_level,
            "mood_score": 6,
            "focus_score": 6,
            "study_consistency": consistency_score,
            "late_night_study": 0,
            "environment_Hostel": 1
        }
    input_df = pd.DataFrame([input_data])

    input_df = input_df.reindex(
            columns=model_columns,
            fill_value=0
        )

    performance_prediction = (
            performance_model.predict(input_df)[0]
        )

    burnout_prediction = (
            burnout_model.predict(input_df)[0]
        )

    recommendations = generate_recommendations(
            input_data
        )

    student_dates = sorted(
    pd.to_datetime(
        student_history["date"].unique()
    )
)

    if len(student_dates) == 0:
        running_streak = 0
    else:
        running_streak = 1  

    for i in range(
        len(student_dates) - 1,
        0,
        -1
    ):

        diff = (
            student_dates[i]
            - student_dates[i - 1]
        ).days

        if diff == 1:
            running_streak += 1

        else:
            break

    recent_history = student_history.tail(15)
    chart_dates = list(
    recent_history["date"]
)

    chart_study_hours = list(
    recent_history["study_hours"]
)
    
    study_dates = list(
    student_history["date"]
)
    return render_template(
            "result.html",
            performance=round(performance_prediction, 2),
            burnout=burnout_prediction,
            recommendations=recommendations,
            streak = running_streak,
            history=student_history.to_dict(orient="records"),
            chart_dates = chart_dates,
            chart_study_hours = chart_study_hours,
            study_dates = study_dates
        )
    



@app.route("/add-entry", methods=["POST"])
def add_entry():

    if "username" not in session:
     return redirect("/")

    username = session["username"]
    selected_date = request.form["date"]
    study_hours = float(request.form["study_hours"])
    sleep_hours = float(request.form["sleep_hours"])
    screen_time = float(request.form["screen_time"])
    stress_level = int(request.form["stress_level"])

    new_log = {
    "username": username,
    "date": selected_date,
    "study_hours": study_hours,
    "sleep_hours": sleep_hours,
    "screen_time": screen_time,
    "stress_level": stress_level,
    }
    log_df = pd.DataFrame([new_log])

    csv_file = "student_logs.csv"

    if os.path.exists(csv_file):
        try:

             old_df = pd.read_csv(csv_file)

        except pd.errors.EmptyDataError:

            old_df = pd.DataFrame()

        duplicate_entry = old_df[
        (old_df["username"] == username) &
        (old_df["date"] == selected_date)
        ]

        if not duplicate_entry.empty:

            return """
            Entry already exists for this student on this date.
            """

        updated_df = pd.concat(
            [old_df, log_df],
            ignore_index=True
        )

    else:

        updated_df = log_df

    updated_df.to_csv(csv_file, index=False)

    return redirect("/dashboard")

    
@app.route("/entry-form")

def entry_form():

    if "username" not in session:

        return redirect("/")

    return render_template(
        "index.html"
    )


@app.route("/logout")

def logout():

    session.clear()

    return redirect("/")


@app.route("/forgot-password")
def forgot_password():

    return render_template(
        "forgot_password.html"
    )



@app.route("/send-otp", methods=["POST"])
def send_otp():

    username = request.form["username"]

    email = request.form["email"]

    users_df = pd.read_csv(
        "users.csv"
    )

    matched_user = users_df[

        (users_df["username"] == username)

        &

        (users_df["email"] == email)

    ]

    if matched_user.empty:

        return "Invalid details"

    otp = random.randint(
        100000,
        999999
    )

    session["otp"] = str(otp)

    session["reset_username"] = username

    sender_email = "arpitahalwasia@gmail.com"
    app_password = os.getenv(
    "EMAIL_PASSWORD"
)

    message = MIMEText(
        f"Your OTP is: {otp}"
    )

    message["Subject"] = "StudyPulse Password Reset OTP"

    message["From"] = sender_email

    message["To"] = email

    server = smtplib.SMTP(
        "smtp.gmail.com",
        587
    )

    server.starttls()

    server.login(
        sender_email,
        app_password
    )

    server.send_message(message)

    server.quit()

    return redirect("/verify-otp")




@app.route("/verify-otp")
def verify_otp():

    return render_template(
        "verify_otp.html"
    )


@app.route("/check-otp", methods=["POST"])
def check_otp():

    entered_otp = request.form["otp"]

    real_otp = session["otp"]

    if entered_otp == real_otp:

        return redirect(
            "/reset-password"
        )

    else:

        return "Invalid OTP"
    


@app.route("/reset-password")
def reset_password():

    return render_template(
        "reset_password.html"
    )


@app.route("/update-password", methods=["POST"])
def update_password():

    new_password = request.form[
        "new_password"
    ]

    username = session[
        "reset_username"
    ]

    users_df = pd.read_csv(
        "users.csv"
    )

    users_df.loc[

        users_df["username"] == username,

        "password"

    ] = new_password

    users_df.to_csv(
        "users.csv",
        index=False
    )

    session.pop("otp", None)
    session.pop("reset_username", None)

    return redirect("/")


if __name__ == "__main__":
    app.run(debug=True)