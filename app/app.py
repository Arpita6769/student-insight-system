from flask import Flask, render_template, request , redirect , session
import pickle
import pandas as pd
import os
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

            return render_template(
                 "index.html")

        else:

            return "Invalid credentials"

    return render_template(
        "login.html"
    )


@app.route("/predict", methods=["POST"])
def predict():
    student_name = request.form["student_name"]
    selected_date = request.form["date"]
    study_hours = float(request.form["study_hours"])
    sleep_hours = float(request.form["sleep_hours"])
    screen_time = float(request.form["screen_time"])
    stress_level = int(request.form["stress_level"])

    new_log = {
    "student_name": student_name,
    "date": selected_date,
    "study_hours": study_hours,
    "sleep_hours": sleep_hours,
    "screen_time": screen_time,
    "stress_level": stress_level,
    }
    log_df = pd.DataFrame([new_log])

    csv_file = "student_logs.csv"

    if os.path.exists(csv_file):

        old_df = pd.read_csv(csv_file)

        duplicate_entry = old_df[
        (old_df["student_name"] == student_name) &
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

    student_history = updated_df[
        updated_df["student_name"] == student_name
    ]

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

    chart_dates = list(
    student_history["date"]
)

    chart_study_hours = list(
    student_history["study_hours"]
)
    return render_template(
            "result.html",
            performance=round(performance_prediction, 2),
            burnout=burnout_prediction,
            recommendations=recommendations,
            streak = running_streak,
            history=student_history.to_dict(orient="records"),
            chart_dates = chart_dates,
            chart_study_hours = chart_study_hours
        )


if __name__ == "__main__":
    app.run(debug=True)