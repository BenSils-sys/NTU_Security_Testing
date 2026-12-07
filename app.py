
from flask import Flask, render_template, session
from demos.demo_a_rbac import demo_a
from demos.demo_b_siem import demo_b
from demos.demo_c_vulnerability import demo_c
from demos.demo_d_disaster_recovery import demo_d

app = Flask(__name__)
app.secret_key = "ntu-testing-secret-key"

app.register_blueprint(demo_a)
app.register_blueprint(demo_b)
app.register_blueprint(demo_c)
app.register_blueprint(demo_d)


@app.route("/")
def home():
    return render_template("index.html", user=session.get("user"))


if __name__ == "__main__":
    app.run(debug=True)
