import pytest

from job_alert_bot.classify import classify


@pytest.mark.parametrize(
    ("title", "category", "seniority"),
    [
        ("Senior Software Engineer, Backend", "engineering", "senior"),
        ("Staff Machine Learning Engineer", "ai_ml", "lead"),
        ("Applied AI Engineer, Mid-Market Enterprise", "ai_ml", None),
        ("DevOps Engineer", "devops", None),
        ("Site Reliability Engineer II", "devops", "mid"),
        ("Platform Engineer", "devops", None),
        ("DevSecOps Engineer", "security", None),
        ("QA Automation Engineer", "qa", None),
        ("Senior Data Analyst", "data", "senior"),
        ("UX/UI Designer", "design", None),
        ("Product Owner", "product", None),
        ("Product Manager", "product", None),
        ("Technical Support Engineer (L2)", "support", "mid"),
        ("IT Support Specialist", "support", None),
        ("Engineering Manager, Payments", "management", "manager"),
        ("Member of Technical Staff", "engineering", None),
        ("Forward Deployed Engineer (FDE), Financial Services", "engineering", None),
        ("Softwareentwickler (m/w/d) Java", "engineering", None),
        ("Werkstudent Softwareentwicklung", "engineering", "intern"),
        ("Fachinformatiker Systemintegration (m/w/d)", "infrastructure", None),
        ("Data Engineer Intern", "data", "intern"),
        ("Software Engineer, New Grad", "engineering", "junior"),
        ("Principal Software Development Engineer, Design Systems (Web)", "engineering", "lead"),
        ("Design Systems Designer", "design", None),
        ("Stage: DevOps et processus CI/CD (F/H)", "devops", "intern"),
        ("Senior Hardware DevOps Engineer (Linux & Bare Metal)", "devops", "senior"),
    ],
)
def test_it_titles(title, category, seniority):
    result = classify(title)
    assert result.category == category
    assert result.seniority == seniority


@pytest.mark.parametrize(
    "title",
    [
        "Account Executive",
        "Sales Engineer",
        "Mechanical Engineer",
        "Customer Support Specialist",
        "Senior Product Marketing Manager",
        "Graphic Designer",
        "Recruiter",
        "Corporate Accounting Analyst",
        "Hardware Design Engineer",
        "PCB Layout Engineer",
    ],
)
def test_non_it_titles(title):
    assert classify(title).category is None


def test_department_helps_generic_engineer_titles():
    assert classify("Engineer", department="Software Engineering").category == "engineering"
    assert classify("Engineer").category is None
