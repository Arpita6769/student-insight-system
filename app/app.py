from flask import Flask, render_template, request

app = Flask(__name__)

@app.route("/")
def home():
    return render_template("index.html")


@app.route("/predict", methods=["POST"])
def predict():

    study_hours = request.form["study_hours"]

    sleep_hours = request.form["sleep_hours"]

    screen_time = request.form["screen_time"]

    stress_level = request.form["stress_level"]

    study_consistency = request.form["study_consistency"]

    return f"""
    Study Hours: {study_hours}<br>
    Sleep Hours: {sleep_hours}<br>
    Screen Time: {screen_time}<br>
    Stress Level: {stress_level}<br>
    Study Consistency: {study_consistency}
    """


if __name__ == "__main__":
    app.run(debug=True)