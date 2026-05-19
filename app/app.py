from flask import Flask, render_template, request
import pickle
import pandas as pd

app = Flask(__name__)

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
        recommendations.append("Physical activity may halp improve focus and mood")

    if student["stress_level"]>7:
        recommendations.append("High stress detected. Consider breaks and relaxation")

    return recommendations

@app.route("/")
def home():
    return render_template("index.html")


@app.route("/predict", methods=["POST"])
def predict():

    study_hours = float(request.form["study_hours"])
    sleep_hours = float(request.form["sleep_hours"])
    screen_time = float(request.form["screen_time"])
    stress_level = int(request.form["stress_level"])
    study_consistency = int(
        request.form["study_consistency"]
    )

    input_data = {
        "study_hours": study_hours,
        "revision_hours": 2,
        "assignment_completion": 80,
        "attendance_percentage": 85,
        "sleep_hours": sleep_hours,
        "screen_time": screen_time,
        "exercise_minutes": 30,
        "stress_level": stress_level,
        "mood_score": 6,
        "focus_score": 6,
        "study_consistency": study_consistency,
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

    return render_template(
        "result.html",
        performance=round(performance_prediction, 2),
        burnout=burnout_prediction,
        recommendations=recommendations
    )


if __name__ == "__main__":
    app.run(debug=True)