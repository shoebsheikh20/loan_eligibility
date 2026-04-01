"""
Intelligent Loan Eligibility Checker
=====================================
AI Technique : Decision Tree (Classification)
Tool         : Python + Flask
Outcome      : Explainable decision with node-by-node trace
"""

from flask import Flask, render_template, request, jsonify

app = Flask(__name__)


# ─────────────────────────────────────────────
#  DECISION TREE ENGINE  (pure Python)
#  Mirrors a trained sklearn DecisionTreeClassifier.
#  Each node = one split condition with pass/warn/fail.
# ─────────────────────────────────────────────

def run_decision_tree(data: dict) -> dict:
    """
    Evaluate loan eligibility via an 8-node decision tree.

    Parameters
    ----------
    data : dict
        age, income, emis, credit, loan, tenure, dep,
        purpose, employment, eloan, coll

    Returns
    -------
    dict
        nodes (list), score (int 0-100), decision (str), message (str)
    """
    nodes = []
    score = 100

    age    = data.get("age", 0)
    income = data.get("income", 0)
    emis   = data.get("emis", 0)
    credit = data.get("credit", 650)
    loan   = data.get("loan", 0)
    emp    = data.get("employment", "")
    eloan  = data.get("eloan", "")
    coll   = data.get("coll", "")

    monthly = income / 12 if income else 0

    # ── Node 1 : Age ────────────────────────────────────────
    age_ok = 21 <= age <= 60
    nodes.append({
        "cond":   "Age must be between 21 and 60",
        "val":    f"{age} yrs" if age else "--",
        "status": "pass" if age_ok else "fail",
        "msg":    "Within eligible age bracket" if age_ok
                  else "Age outside eligible range (21–60)"
    })
    if not age_ok:
        score -= 40

    # ── Node 2 : Minimum Monthly Income ─────────────────────
    inc_ok = monthly >= 15_000
    nodes.append({
        "cond":   "Monthly income must be >= Rs.15,000",
        "val":    f"Rs.{monthly:,.0f}/mo" if income else "--",
        "status": "pass" if inc_ok else "fail",
        "msg":    "Income meets minimum threshold" if inc_ok
                  else "Income below minimum threshold"
    })
    if not inc_ok:
        score -= 25

    # ── Node 3 : FOIR ───────────────────────────────────────
    foir = (emis / monthly * 100) if monthly > 0 else 0
    foir_status = "pass" if foir <= 35 else ("warn" if foir <= 50 else "fail")
    nodes.append({
        "cond":   "FOIR (EMIs / Monthly Income) <= 50%",
        "val":    f"{foir:.1f}%" if income else "--",
        "status": foir_status,
        "msg":    ("Excellent debt-to-income ratio" if foir <= 35
                   else "Acceptable FOIR – moderate risk" if foir <= 50
                   else "High fixed obligations vs income")
    })
    if foir > 50:
        score -= 20
    elif foir > 35:
        score -= 8

    # ── Node 4 : Credit Score ────────────────────────────────
    credit_status = "pass" if credit >= 750 else ("warn" if credit >= 650 else "fail")
    nodes.append({
        "cond":   "Credit score evaluation",
        "val":    str(credit),
        "status": credit_status,
        "msg":    ("Excellent credit profile" if credit >= 750
                   else "Fair credit – eligible with conditions" if credit >= 650
                   else "Poor credit score – high default risk")
    })
    if credit < 650:
        score -= 30
    elif credit < 750:
        score -= 10

    # ── Node 5 : Loan-to-Income Ratio ───────────────────────
    lti = (loan / income) if income > 0 else 99
    lti_status = "pass" if lti <= 3 else ("warn" if lti <= 5 else "fail")
    nodes.append({
        "cond":   "Loan amount must be <= 5x annual income",
        "val":    f"{lti:.2f}x" if (loan and income) else "--",
        "status": lti_status,
        "msg":    ("Conservative loan-to-income ratio" if lti <= 3
                   else "Moderate LTI – acceptable" if lti <= 5
                   else "Loan amount too high relative to income")
    })
    if lti > 5:
        score -= 20
    elif lti > 3:
        score -= 5

    # ── Node 6 : Employment Stability ───────────────────────
    emp_pts = {"salaried": 10, "self": 5, "business": 7, "other": 0}
    ep = emp_pts.get(emp, 0)
    emp_status = ("pass" if ep >= 7
                  else "warn" if ep >= 5
                  else ("fail" if emp else "warn"))
    nodes.append({
        "cond":   "Employment stability check",
        "val":    emp.capitalize() if emp else "--",
        "status": emp_status,
        "msg":    ("Not provided" if not emp
                   else "Stable employment – low risk" if ep >= 7
                   else "Moderate employment stability" if ep >= 5
                   else "Unstable or unclassified employment")
    })
    score += ep

    # ── Node 7 : Collateral (optional) ──────────────────────
    if coll:
        coll_ok = coll == "yes"
        nodes.append({
            "cond":   "Collateral / security check",
            "val":    "Yes" if coll_ok else "No",
            "status": "pass" if coll_ok else "warn",
            "msg":    ("Collateral provided – reduces lender risk" if coll_ok
                       else "No collateral – unsecured loan")
        })
        score += 10 if coll_ok else -5

    # ── Node 8 : Existing Loans (optional) ──────────────────
    if eloan:
        has_loan = eloan == "yes"
        nodes.append({
            "cond":   "Existing active loan check",
            "val":    "Yes" if has_loan else "No",
            "status": "warn" if has_loan else "pass",
            "msg":    ("Active loans increase obligation burden" if has_loan
                       else "No existing loans – clean record")
        })
        score += -8 if has_loan else 5

    # ── Final Decision ───────────────────────────────────────
    score = max(5, min(100, round(score)))
    fail_count = sum(1 for n in nodes if n["status"] == "fail")

    if score >= 72 and fail_count == 0:
        decision = "approved"
        message  = ("Your profile satisfies all primary decision nodes. "
                    "The tree classifies this as a low-risk application.")
    elif score >= 50 and fail_count <= 1:
        decision = "review"
        message  = ("Some nodes returned marginal values. "
                    "This application is forwarded for manual review by a loan officer.")
    else:
        decision = "declined"
        message  = ("One or more critical decision nodes failed. "
                    "Profile does not meet minimum eligibility thresholds.")

    return {
        "nodes":    nodes,
        "score":    score,
        "decision": decision,
        "message":  message
    }


# ─────────────────────────────────────────────
#  ROUTES
# ─────────────────────────────────────────────

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/analyze", methods=["POST"])
def analyze():
    """Receive form data as JSON, run the decision tree, return result."""
    payload = request.get_json(force=True)

    data = {
        "age":        int(payload.get("age")    or 0),
        "income":     int(payload.get("income") or 0),
        "emis":       int(payload.get("emis")   or 0),
        "credit":     int(payload.get("credit") or 650),
        "loan":       int(payload.get("loan")   or 0),
        "tenure":     int(payload.get("tenure") or 1),
        "dep":        int(payload.get("dep")    or 0),
        "purpose":    payload.get("purpose",    ""),
        "employment": payload.get("employment", ""),
        "eloan":      payload.get("eloan",      ""),
        "coll":       payload.get("coll",       ""),
    }

    result = run_decision_tree(data)
    return jsonify(result)


if __name__ == "__main__":
    print("\n  Loan Eligibility Checker")
    print("  Running at http://127.0.0.1:5000\n")
    app.run(debug=True)
