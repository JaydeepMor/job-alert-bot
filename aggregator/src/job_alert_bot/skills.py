"""Skill tags detected in job titles and descriptions.

Each entry maps a display name to the spellings that count as that skill.
Patterns are matched on lower-cased text unless listed in CASE_SENSITIVE.
To add a skill, append it here and add a test in tests/test_skills.py.
"""

from __future__ import annotations

import re
from functools import lru_cache

SKILLS: dict[str, list[str]] = {
    # Languages
    "Python": [r"python"],
    "Java": [r"java(?!\s*script)"],
    "JavaScript": [r"javascript", r"java script", r"ecmascript"],
    "TypeScript": [r"typescript"],
    "Go": [r"golang"],
    "Rust": [r"rust(?:lang)?"],
    "C++": [r"c\+\+", r"cpp"],
    "C#": [r"c#", r"c sharp"],
    "Ruby": [r"ruby"],
    "PHP": [r"php"],
    "Kotlin": [r"kotlin"],
    "Swift": [r"swift(?!ui)"],
    "Scala": [r"scala"],
    "Elixir": [r"elixir"],
    "Erlang": [r"erlang"],
    "Haskell": [r"haskell"],
    "Clojure": [r"clojure"],
    "Perl": [r"perl"],
    "Dart": [r"dart"],
    "Objective-C": [r"objective-c", r"objective c", r"objc"],
    "Lua": [r"lua"],
    "Julia": [r"julia"],
    "MATLAB": [r"matlab"],
    "Bash": [r"bash", r"shell scripting", r"shell script\w*"],
    "PowerShell": [r"powershell"],
    "SQL": [r"sql", r"t-sql", r"pl/sql", r"plsql"],
    "Solidity": [r"solidity"],
    "Zig": [r"ziglang"],
    "COBOL": [r"cobol"],
    # Frontend
    "React": [r"react(?:\.?js)?(?! native)"],
    "Next.js": [r"next\.?js"],
    "Vue.js": [r"vue(?:\.?js)?"],
    "Nuxt": [r"nuxt(?:\.?js)?"],
    "Angular": [r"angular(?:js)?"],
    "Svelte": [r"svelte(?:kit)?"],
    "Redux": [r"redux"],
    "HTML": [r"html5?"],
    "CSS": [r"css3?"],
    "Tailwind CSS": [r"tailwind(?:\s?css)?"],
    "Sass": [r"sass", r"scss"],
    "Webpack": [r"webpack"],
    "jQuery": [r"jquery"],
    # Backend and APIs
    "Node.js": [r"node\.?js", r"nodejs"],
    "Express": [r"express\.?js"],
    "NestJS": [r"nest\.?js"],
    "Django": [r"django"],
    "Flask": [r"flask"],
    "FastAPI": [r"fastapi"],
    "Spring": [r"spring boot", r"spring framework", r"springboot"],
    "Ruby on Rails": [r"ruby on rails", r"rails"],
    "Laravel": [r"laravel"],
    "Symfony": [r"symfony"],
    ".NET": [r"\.net", r"dotnet", r"asp\.net", r"\.net core"],
    "GraphQL": [r"graphql"],
    "REST APIs": [r"rest(?:ful)? api\w*", r"rest services"],
    "gRPC": [r"grpc"],
    "Microservices": [r"micro-?services?"],
    # Mobile
    "iOS": [r"ios"],
    "Android": [r"android"],
    "React Native": [r"react native"],
    "Flutter": [r"flutter"],
    "SwiftUI": [r"swiftui"],
    "Jetpack Compose": [r"jetpack compose"],
    # Databases and data
    "PostgreSQL": [r"postgres(?:ql)?"],
    "MySQL": [r"mysql", r"mariadb"],
    "MongoDB": [r"mongo(?:db)?"],
    "Redis": [r"redis"],
    "Elasticsearch": [r"elastic ?search", r"opensearch"],
    "Cassandra": [r"cassandra"],
    "DynamoDB": [r"dynamo ?db"],
    "SQL Server": [r"sql server", r"mssql"],
    "Oracle DB": [r"oracle (?:database|db)", r"oracle sql"],
    "ClickHouse": [r"clickhouse"],
    "Snowflake": [r"snowflake"],
    "BigQuery": [r"bigquery", r"big query"],
    "Redshift": [r"redshift"],
    "Databricks": [r"databricks"],
    "Spark": [r"spark", r"pyspark"],
    "Hadoop": [r"hadoop", r"hdfs"],
    "Kafka": [r"kafka"],
    "Airflow": [r"airflow"],
    "dbt": [r"dbt"],
    "Flink": [r"flink"],
    "Pandas": [r"pandas"],
    "NumPy": [r"numpy"],
    "Tableau": [r"tableau"],
    "Power BI": [r"power ?bi"],
    "Looker": [r"looker"],
    "ETL": [r"etl", r"elt"],
    # AI and ML
    "Machine Learning": [r"machine learning", r"ml models?"],
    "Deep Learning": [r"deep learning"],
    "PyTorch": [r"pytorch", r"torch"],
    "TensorFlow": [r"tensorflow"],
    "Keras": [r"keras"],
    "scikit-learn": [r"scikit-?learn", r"sklearn"],
    "JAX": [r"jax"],
    "Hugging Face": [r"hugging ?face", r"transformers library"],
    "LLMs": [r"llms?", r"large language models?", r"generative ai", r"genai", r"gpt-?\d"],
    "LangChain": [r"langchain", r"langgraph", r"llamaindex"],
    "RAG": [r"rag", r"retrieval[- ]augmented"],
    "NLP": [r"nlp", r"natural language processing"],
    "Computer Vision": [r"computer vision", r"opencv"],
    "MLOps": [r"mlops", r"ml ops", r"mlflow", r"kubeflow"],
    "CUDA": [r"cuda"],
    "XGBoost": [r"xgboost", r"lightgbm"],
    # Cloud, DevOps and infrastructure
    "AWS": [r"aws", r"amazon web services"],
    "Azure": [r"azure"],
    "Google Cloud": [r"gcp", r"google cloud"],
    "Docker": [r"docker", r"containeri[sz]ation"],
    "Kubernetes": [r"kubernetes", r"k8s", r"eks", r"aks", r"gke"],
    "OpenShift": [r"openshift"],
    "Helm": [r"helm"],
    "Terraform": [r"terraform", r"opentofu"],
    "Pulumi": [r"pulumi"],
    "CloudFormation": [r"cloudformation"],
    "Ansible": [r"ansible"],
    "Jenkins": [r"jenkins"],
    "GitHub Actions": [r"github actions"],
    "GitLab CI": [r"gitlab ci", r"gitlab-ci"],
    "Argo CD": [r"argo ?cd", r"argo workflows"],
    "CI/CD": [r"ci/cd", r"ci / cd", r"continuous integration", r"continuous delivery", r"continuous deployment"],
    "Linux": [r"linux", r"ubuntu", r"rhel", r"debian", r"centos"],
    "Nginx": [r"nginx"],
    "Serverless": [r"serverless", r"aws lambda", r"cloud functions"],
    "Prometheus": [r"prometheus"],
    "Grafana": [r"grafana"],
    "Datadog": [r"datadog"],
    "Splunk": [r"splunk"],
    "OpenTelemetry": [r"opentelemetry", r"otel"],
    "Istio": [r"istio", r"service mesh"],
    "Networking": [r"tcp/ip", r"dns", r"bgp", r"vpn", r"firewalls?", r"routing and switching"],
    # Security
    "Application Security": [r"owasp", r"appsec", r"application security", r"sast", r"dast"],
    "Cloud Security": [r"cloud security", r"cspm"],
    "SIEM": [r"siem"],
    "IAM": [r"iam", r"identity and access management", r"okta", r"active directory", r"entra id"],
    "Penetration Testing": [r"penetration testing", r"pen ?testing", r"burp suite"],
    # QA
    "Selenium": [r"selenium"],
    "Cypress": [r"cypress"],
    "Playwright": [r"playwright"],
    "Jest": [r"jest"],
    "JUnit": [r"junit"],
    "pytest": [r"pytest"],
    "Appium": [r"appium"],
    "Postman": [r"postman"],
    "JMeter": [r"jmeter", r"gatling", r"k6"],
    "Test Automation": [r"test automation", r"automated testing", r"automation testing"],
    # Design and product
    "Figma": [r"figma"],
    "Adobe XD": [r"adobe xd"],
    "User Research": [r"user research", r"usability testing"],
    "Design Systems": [r"design systems?"],
    "Agile": [r"agile", r"scrum", r"kanban"],
    "Jira": [r"jira"],
    # Platforms and other
    "Git": [r"git(?!hub|lab)"],
    "SAP": [r"sap (?:s/4|hana|abap|erp|basis)", r"s/4 ?hana", r"abap"],
    "Salesforce": [r"salesforce", r"apex"],
    "ServiceNow": [r"servicenow"],
    "Unity": [r"unity3d", r"unity engine", r"unity developer"],
    "Unreal Engine": [r"unreal engine", r"unreal"],
    "WebAssembly": [r"webassembly", r"wasm"],
    "Blockchain": [r"blockchain", r"web3", r"ethereum", r"smart contracts?"],
    "Embedded": [r"embedded (?:systems?|software|c)", r"rtos", r"firmware"],
}

# Spellings that are ordinary words in lower case and only count with this exact casing.
CASE_SENSITIVE: dict[str, list[str]] = {
    "Go": [r"Go(?= |,|/|\))", r"Go lang"],
    "R": [r"R(?= (?:programming|language|studio)|,| and Python)", r"RStudio"],
    "C": [r"C(?=/C\+\+|, C\+\+| and C\+\+)"],
}

_BOUNDARY_START = r"(?<![\w.#+/-])"
_BOUNDARY_END = r"(?![\w#+])"


@lru_cache(maxsize=1)
def _compiled() -> list[tuple[str, re.Pattern[str], bool]]:
    compiled: list[tuple[str, re.Pattern[str], bool]] = []
    for name, patterns in SKILLS.items():
        rx = re.compile(_BOUNDARY_START + "(?:" + "|".join(patterns) + ")" + _BOUNDARY_END)
        compiled.append((name, rx, False))
    for name, patterns in CASE_SENSITIVE.items():
        rx = re.compile(r"(?<![\w.#+/-])(?:" + "|".join(patterns) + ")")
        compiled.append((name, rx, True))
    return compiled


def extract_skills(*texts: str | None, limit: int = 25) -> list[str]:
    """Return skill names found in the given texts, in a stable order, at most `limit`."""
    original = "\n".join(t for t in texts if t)
    if not original:
        return []
    lowered = original.lower()
    found: list[str] = []
    for name, rx, case_sensitive in _compiled():
        if name in found:
            continue
        if rx.search(original if case_sensitive else lowered):
            found.append(name)
            if len(found) >= limit:
                break
    return found


def all_skill_names() -> list[str]:
    return sorted(set(SKILLS) | set(CASE_SENSITIVE), key=str.lower)
