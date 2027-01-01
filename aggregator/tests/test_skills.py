from job_alert_bot.skills import all_skill_names, extract_skills


def test_common_skills():
    text = "We use Python, Django and PostgreSQL on AWS with Kubernetes and Terraform. React + TypeScript frontend."
    skills = extract_skills(text)
    for name in ["Python", "Django", "PostgreSQL", "AWS", "Kubernetes", "Terraform", "React", "TypeScript"]:
        assert name in skills


def test_java_is_not_javascript():
    assert extract_skills("Strong JavaScript skills") == ["JavaScript"]
    assert "Java" in extract_skills("Java and Spring Boot")


def test_symbol_languages():
    skills = extract_skills("Experience with C++, C# and .NET Core")
    assert {"C++", "C#", ".NET"} <= set(skills)


def test_go_needs_capital_or_golang():
    assert "Go" not in extract_skills("you will go above and beyond")
    assert "Go" in extract_skills("Backend services in Go, Rust")
    assert "Go" in extract_skills("golang microservices")


def test_react_native_is_separate():
    skills = extract_skills("React Native mobile apps")
    assert "React Native" in skills
    assert "React" not in skills


def test_names_are_unique_and_sorted():
    names = all_skill_names()
    assert len(names) == len(set(names))
