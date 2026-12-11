"""Database seeding script."""
from __future__ = annotations

import json
import os
import uuid
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.db import async_session_maker, init_db
from app.core.security import hash_password
from app.models.user import User
from app.models.profile import Profile
from app.models.source import Source
from app.models.job import Job
from app.models.skill import Skill
from app.core.logging import get_logger


settings = get_settings()
logger = get_logger(__name__)

# 300+ common skills with aliases
SKILLS_DATA = [
    # Programming Languages
    ("Python", ["py", "python3", "python2"]),
    ("JavaScript", ["js", "ecmascript", "es6", "es2015"]),
    ("TypeScript", ["ts", "typescriptlang"]),
    ("Java", ["java8", "java11", "java17", "jvm"]),
    ("C++", ["cpp", "cplusplus", "cxx"]),
    ("C#", ["csharp", "dotnet", "net"]),
    ("Go", ["golang", "go1"]),
    ("Rust", ["rustlang"]),
    ("Ruby", ["ruby2", "ruby3", "rb"]),
    ("PHP", ["php7", "php8"]),
    ("Swift", ["swiftui", "ios"]),
    ("Kotlin", ["kt", "android"]),
    ("Scala", ["scala2", "scala3"]),
    ("R", ["rstats", "rlang"]),
    ("MATLAB", ["matlab"]),
    ("SQL", ["sqlserver", "mysql", "postgresql", "sqlite"]),
    ("HTML", ["html5", "hypertext markup language"]),
    ("CSS", ["css3", "cascading style sheets"]),
    ("Bash", ["shell", "sh", "zsh", "fish"]),
    ("PowerShell", ["ps1", "pwsh"]),
    ("Perl", ["perl5", "perl6"]),
    ("Lua", ["lua5"]),
    ("Dart", ["dartlang", "flutter"]),
    ("Elixir", ["elixirlang"]),
    ("Haskell", ["haskelllang"]),
    ("Clojure", ["clojurelang"]),
    ("F#", ["fsharp", "fsh"]),
    ("Groovy", ["groovylang"]),
    ("Objective-C", ["objc", "obj-c"]),
    ("Assembly", ["asm", "x86", "arm"]),
    ("VBA", ["visual basic for applications"]),
    ("Solidity", ["soliditylang", "ethereum"]),
    ("Vyper", ["vyperlang"]),

    # Frontend Frameworks
    ("React", ["reactjs", "react.js", "hooks"]),
    ("Vue", ["vuejs", "vue.js", "nuxt", "nuxtjs"]),
    ("Angular", ["angularjs", "angular2+", "ng"]),
    ("Svelte", ["sveltekit", "sveltejs"]),
    ("Next.js", ["nextjs", "next.js", "react framework"]),
    ("Remix", ["remix.run", "remixjs"]),
    ("Astro", ["astro.build", "astrojs"]),
    ("Gatsby", ["gatsbyjs", "gatsby.js"]),
    ("jQuery", ["jquery", "jquery3"]),
    ("Bootstrap", ["bootstrap4", "bootstrap5", "bs"]),
    ("Tailwind CSS", ["tailwind", "tailwindcss", "tw"]),
    ("Material UI", ["mui", "materialui", "material-ui"]),
    ("Chakra UI", ["chakra", "chakraui"]),
    ("Styled Components", ["styled-components", "styled"]),
    ("Emotion", ["emotioncss", "@emotion"]),
    ("Redux", ["reduxjs", "redux-toolkit", "rtk"]),
    ("Zustand", ["zustandjs"]),
    ("Recoil", ["recoiljs"]),
    ("Jotai", ["jotai"]),
    ("React Query", ["tanstack query", "react-query"]),
    ("SWR", ["swr", "stale-while-revalidate"]),
    ("GraphQL", ["graphql", "apollo", "urql"]),
    ("Webpack", ["webpack5", "bundler"]),
    ("Vite", ["vitejs", "vite"]),
    ("Rollup", ["rollupjs"]),
    ("ESBuild", ["esbuild"]),
    ("Parcel", ["parceljs"]),
    ("Storybook", ["storybookjs"]),
    ("Jest", ["jestjs", "testing"]),
    ("Cypress", ["cypress.io", "e2e testing"]),
    ("Playwright", ["playwrightjs", "e2e"]),
    ("Testing Library", ["rtl", "react-testing-library"]),
    ("Vitest", ["vitestjs"]),

    # Backend Frameworks
    ("Node.js", ["node", "nodejs", "express", "fastify", "koa", "nestjs", "hapi"]),
    ("Deno", ["deno", "denoland"]),
    ("Bun", ["bun.sh", "bunjs"]),
    ("Python", ["django", "flask", "fastapi", "starlette", "aiohttp", "tornado"]),
    ("Java", ["spring", "springboot", "spring-boot", "quarkus", "micronaut"]),
    ("Go", ["gin", "echo", "fiber", "chi", "gorilla", "go-kit"]),
    ("Rust", ["actix", "axum", "warp", "rocket", "tide"]),
    ("Ruby", ["rails", "ruby on rails", "sinatra", "hanami"]),
    ("PHP", ["laravel", "symfony", "codeigniter", "slim", "lumen"]),
    ("C#", ["asp.net", "aspnetcore", ".net core", ".net 6", ".net 7", ".net 8"]),
    ("Kotlin", ["ktor", "spring boot kotlin"]),
    ("Scala", ["play", "akka", "http4s", "zio"]),
    ("Elixir", ["phoenix", "phoenix framework"]),

    # Databases
    ("PostgreSQL", ["postgres", "psql", "pg"]),
    ("MySQL", ["mysql", "mariadb"]),
    ("MongoDB", ["mongo", "mongoose"]),
    ("Redis", ["redis", "key-value"]),
    ("Elasticsearch", ["es", "elastic", "opensearch"]),
    ("SQLite", ["sqlite3", "sqlite"]),
    ("DynamoDB", ["dynamodb", "aws dynamodb"]),
    ("Cassandra", ["cassandra", "cql"]),
    ("Neo4j", ["neo4j", "graph database"]),
    ("Snowflake", ["snowflake", "data warehouse"]),
    ("BigQuery", ["bigquery", "google bigquery"]),
    ("Redshift", ["redshift", "aws redshift"]),
    ("ClickHouse", ["clickhouse", "clickhouse db"]),
    ("TimescaleDB", ["timescaledb", "time series"]),
    ("InfluxDB", ["influxdb", "time series db"]),
    ("Firebase", ["firebase", "firestore", "realtime database"]),
    ("Supabase", ["supabase", "postgres backend"]),
    ("PlanetScale", ["planetscale", "mysql serverless"]),
    ("CockroachDB", ["cockroachdb", "distributed sql"]),
    ("TiDB", ["tidb", "htap"]),
    ("MariaDB", ["mariadb", "mysql fork"]),

    # Cloud Platforms
    ("AWS", ["amazon web services", "ec2", "s3", "lambda", "rds", "ecs", "eks", "fargate"]),
    ("Google Cloud Platform", ["gcp", "google cloud", "gke", "cloud run", "cloud functions", "bigquery"]),
    ("Microsoft Azure", ["azure", "azure functions", "aks", "app service", "cosmos db"]),
    ("DigitalOcean", ["digitalocean", "do", "droplets"]),
    ("Linode", ["linode", "akamai"]),
    ("Vultr", ["vultr"]),
    ("Hetzner", ["hetzner"]),
    ("Cloudflare", ["cloudflare", "workers", "pages", "d1"]),
    ("Vercel", ["vercel", "nextjs hosting"]),
    ("Netlify", ["netlify", "jamstack"]),
    ("Heroku", ["heroku", "paas"]),
    ("Railway", ["railway.app"]),
    ("Render", ["render.com"]),
    ("Fly.io", ["flyio", "fly.io"]),

    # DevOps & Infrastructure
    ("Docker", ["docker", "containerization", "containers"]),
    ("Kubernetes", ["k8s", "k3s", "k3d", "kind", "helm", "kubectl"]),
    ("Terraform", ["tf", "iac", "infrastructure as code"]),
    ("Ansible", ["ansible", "automation", "configuration management"]),
    ("GitHub Actions", ["github actions", "ci/cd", "workflows"]),
    ("GitLab CI", ["gitlab ci", "gitlab pipelines"]),
    ("Jenkins", ["jenkins", "ci server"]),
    ("CircleCI", ["circleci", "circle ci"]),
    ("ArgoCD", ["argocd", "gitops"]),
    ("Flux", ["fluxcd", "gitops"]),
    ("Helm", ["helm charts", "kubernetes package manager"]),
    ("Prometheus", ["prometheus", "monitoring", "metrics"]),
    ("Grafana", ["grafana", "dashboards", "visualization"]),
    ("Datadog", ["datadog", "apm", "observability"]),
    ("New Relic", ["newrelic", "apm"]),
    ("Sentry", ["sentry", "error tracking", "crash reporting"]),
    ("ELK Stack", ["elk", "elasticsearch", "logstash", "kibana"]),
    ("Loki", ["grafana loki", "log aggregation"]),
    ("Tempo", ["grafana tempo", "distributed tracing"]),
    ("Jaeger", ["jaeger", "distributed tracing"]),
    ("OpenTelemetry", ["opentelemetry", "otel", "instrumentation"]),
    ("NGINX", ["nginx", "reverse proxy", "load balancer"]),
    ("Envoy", ["envoy proxy", "service mesh"]),
    ("Istio", ["istio", "service mesh"]),
    ("Linkerd", ["linkerd", "service mesh"]),
    ("Consul", ["consul", "service discovery"]),
    ("Vault", ["hashicorp vault", "secrets management"]),
    ("Packer", ["packer", "image builder"]),
    ("Vagrant", ["vagrant", "dev environments"]),
    ("Linux", ["ubuntu", "debian", "centos", "rhel", "fedora", "arch", "alpine"]),
    ("Windows Server", ["windows server", "iis", "active directory"]),
    ("MacOS", ["macos", "darwin", "apple silicon"]),

    # Data Science & ML
    ("Pandas", ["pandas", "dataframe", "data analysis"]),
    ("NumPy", ["numpy", "numerical python"]),
    ("SciPy", ["scipy", "scientific python"]),
    ("Scikit-learn", ["sklearn", "scikit learn", "machine learning"]),
    ("TensorFlow", ["tf", "tensorflow", "keras"]),
    ("PyTorch", ["pytorch", "torch", "lightning"]),
    ("Keras", ["keras", "tf.keras"]),
    ("Hugging Face", ["huggingface", "transformers", "datasets"]),
    ("LangChain", ["langchain", "llm framework"]),
    ("LlamaIndex", ["llamaindex", "rag"]),
    ("OpenAI API", ["openai", "gpt", "chatgpt", "gpt-4"]),
    ("Anthropic API", ["anthropic", "claude", "claude-3"]),
    ("Vector Databases", ["pinecone", "weaviate", "milvus", "chroma", "qdrant", "pgvector"]),
    ("RAG", ["retrieval augmented generation", "rag"]),
    ("Fine-tuning", ["fine tuning", "lora", "qlora", "peft"]),
    ("MLOps", ["mlops", "mlflow", "kubeflow", "weights & biases", "wandb", "clearml"]),
    ("Data Visualization", ["matplotlib", "seaborn", "plotly", "bokeh", "altair"]),
    ("Tableau", ["tableau", "business intelligence"]),
    ("Power BI", ["power bi", "microsoft bi"]),
    ("Looker", ["looker", "google looker"]),
    ("Metabase", ["metabase", "open source bi"]),
    ("Apache Spark", ["spark", "pyspark", "big data"]),
    ("Apache Kafka", ["kafka", "event streaming", "message queue"]),
    ("Apache Airflow", ["airflow", "workflow orchestration", "dag"]),
    ("dbt", ["dbt", "data build tool", "sql transformation"]),
    ("Fivetran", ["fivetran", "elt", "data integration"]),
    ("Airbyte", ["airbyte", "data integration", "elt"]),

    # Mobile Development
    ("React Native", ["react-native", "rn", "expo"]),
    ("Flutter", ["flutter", "dart", "flutterflow"]),
    ("Swift", ["swiftui", "uikit", "ios development"]),
    ("Kotlin", ["android development", "jetpack compose"]),
    ("Xamarin", ["xamarin", "xamarin.forms", "maui"]),
    ("Ionic", ["ionic framework", "capacitor"]),
    ("NativeScript", ["nativescript", "angular native"]),

    # Testing & Quality
    ("Unit Testing", ["unit tests", "pytest", "jest", "junit", "testng", "xunit"]),
    ("Integration Testing", ["integration tests", "testcontainers"]),
    ("E2E Testing", ["e2e tests", "cypress", "playwright", "selenium", "puppeteer"]),
    ("TDD", ["test driven development", "tdd"]),
    ("BDD", ["behavior driven development", "bdd", "cucumber", "gherkin"]),
    ("Code Coverage", ["code coverage", "coverage", "jacoco", "istanbul"]),
    ("Static Analysis", ["static analysis", "sonarqube", "eslint", "pylint", "mypy", "ruff"]),
    ("Mutation Testing", ["mutation testing", "stryker", "pitest"]),
    ("Property-Based Testing", ["property based testing", "hypothesis", "fast-check"]),
    ("Contract Testing", ["contract testing", "pact", "pactflow"]),
    ("Performance Testing", ["performance testing", "k6", "jmeter", "locust", "gatling"]),
    ("Load Testing", ["load testing", "stress testing", "spike testing"]),
    ("Chaos Engineering", ["chaos engineering", "chaos mesh", "gremlin", "litmus"]),

    # Architecture & Patterns
    ("Microservices", ["microservices", "micro services", "service oriented"]),
    ("Serverless", ["serverless", "faas", "functions as a service"]),
    ("Event-Driven", ["event driven", "event sourcing", "cqrs", "event streaming"]),
    ("Domain-Driven Design", ["ddd", "domain driven design", "domain modeling"]),
    ("Clean Architecture", ["clean architecture", "onion architecture", "hexagonal"]),
    ("CQRS", ["cqrs", "command query responsibility segregation"]),
    ("Event Sourcing", ["event sourcing", "event store"]),
    ("API Design", ["api design", "rest", "graphql", "grpc", "openapi", "swagger"]),
    ("Message Queues", ["rabbitmq", "apache kafka", "nats", "redis streams", "sqs", "pubsub"]),
    ("Service Mesh", ["service mesh", "istio", "linkerd", "consul connect"]),
    ("Observability", ["observability", "monitoring", "logging", "tracing", "metrics"]),
    ("Feature Flags", ["feature flags", "feature toggles", "launchdarkly", "unleash", "ff4j"]),
    ("Caching", ["caching", "redis", "memcached", "cdn", "cache invalidation"]),
    ("Database Design", ["database design", "schema design", "normalization", "denormalization"]),
    ("Distributed Systems", ["distributed systems", "consensus", "raft", "paxos", "cap theorem"]),
    ("Security", ["security", "authentication", "authorization", "oauth2", "oidc", "jwt", "saml"]),
    ("Cryptography", ["cryptography", "encryption", "tls", "ssl", "pki", "hashing"]),
    ("Zero Trust", ["zero trust", "beyondcorp", "identity aware proxy"]),

    # Soft Skills
    ("Communication", ["communication skills", "verbal communication", "written communication"]),
    ("Teamwork", ["teamwork", "collaboration", "cross-functional"]),
    ("Problem Solving", ["problem solving", "analytical thinking", "critical thinking"]),
    ("Leadership", ["leadership", "team lead", "tech lead", "engineering manager"]),
    ("Project Management", ["project management", "agile", "scrum", "kanban", "jira", "asana", "trello"]),
    ("Time Management", ["time management", "prioritization", "productivity"]),
    ("Adaptability", ["adaptability", "flexibility", "learning agility"]),
    ("Creativity", ["creativity", "innovation", "design thinking"]),
    ("Mentoring", ["mentoring", "coaching", "teaching", "knowledge sharing"]),
    ("Code Review", ["code review", "pull requests", "pr review"]),
    ("Documentation", ["documentation", "technical writing", "api docs", "readme"]),
    ("Public Speaking", ["public speaking", "presentations", "conferences", "meetups"]),
    ("Negotiation", ["negotiation", "conflict resolution", "stakeholder management"]),
    ("Customer Focus", ["customer focus", "user empathy", "product thinking"]),
    ("Business Acumen", ["business acumen", "strategic thinking", "roi analysis"]),
]


async def seed_skills(db: AsyncSession):
    """Seed skills table."""
    logger.info("Seeding skills...")
    count = 0
    for name, aliases in SKILLS_DATA:
        result = await db.execute(select(Skill).where(Skill.name == name))
        if not result.scalar_one_or_none():
            skill = Skill(name=name, aliases=aliases)
            db.add(skill)
            count += 1
    await db.flush()
    logger.info("Skills seeded", count=count)


async def seed_sources(db: AsyncSession):
    """Seed sources from sources.json."""
    logger.info("Seeding sources...")
    sources_path = Path(__file__).parent / "sources" / "sources.json"
    if not sources_path.exists():
        logger.warning("sources.json not found")
        return

    with open(sources_path) as f:
        data = json.load(f)

    count = 0
    for source_data in data.get("sources", []):
        result = await db.execute(
            select(Source).where(
                Source.connector_class == source_data["connector_class"],
                Source.config == source_data["config"],
            )
        )
        if not result.scalar_one_or_none():
            source = Source(**source_data)
            db.add(source)
            count += 1
    await db.flush()
    logger.info("Sources seeded", count=count)


async def seed_demo_user(db: AsyncSession):
    """Seed demo user for development."""
    if not settings.seed_demo or settings.is_production:
        return

    logger.info("Seeding demo user...")
    email = "demo@nextstep.local"
    result = await db.execute(select(User).where(User.email == email))
    if result.scalar_one_or_none():
        logger.info("Demo user already exists")
        return

    user = User(
        email=email,
        password_hash=hash_password("DemoPass123!"),
        email_verified=True,
    )
    db.add(user)
    await db.flush()

    # Create profile
    profile = Profile(
        user_id=user.id,
        desired_roles=["Software Engineer", "Backend Engineer", "Full Stack Engineer"],
        skills=["Python", "JavaScript", "TypeScript", "React", "PostgreSQL", "Docker", "AWS", "Git"],
        graduation_year=2024,
        years_experience=2,
        employment_types=["full_time", "internship"],
        preferred_locations=["San Francisco", "New York", "Remote"],
        remote_ok=True,
        notify_email=True,
        notify_frequency="daily",
        timezone="America/Los_Angeles",
        min_match_score=60,
    )
    db.add(profile)
    await db.flush()

    logger.info("Demo user created", email=email, password="DemoPass123!")


async def seed_sample_jobs(db: AsyncSession):
    """Seed sample jobs for local demo."""
    logger.info("Seeding sample jobs...")

    # Get a source to attach jobs to
    result = await db.execute(select(Source).where(Source.enabled == True).limit(1))
    source = result.scalar_one_or_none()
    if not source:
        logger.warning("No enabled sources found, skipping job seeding")
        return

    sample_jobs = [
        {
            "external_id": "sample-1",
            "title": "Senior Software Engineer",
            "title_normalized": "senior software engineer",
            "company": "TechCorp Inc",
            "description": "We are looking for a Senior Software Engineer to join our team. You will work on building scalable backend services using Python and Go. Experience with PostgreSQL, Redis, and Kubernetes required. 5+ years experience.",
            "city": "San Francisco",
            "country": "US",
            "remote_type": "hybrid",
            "employment_type": "full_time",
            "seniority": "senior",
            "min_years": 5,
            "max_years": 10,
            "grad_year_min": 2015,
            "grad_year_max": 2020,
            "required_skills": ["Python", "Go", "PostgreSQL", "Redis", "Kubernetes", "Docker"],
            "preferred_skills": ["AWS", "GraphQL", "gRPC", "CI/CD"],
            "salary_min": 150000,
            "salary_max": 220000,
            "currency": "USD",
            "apply_url": "https://techcorp.example.com/jobs/senior-software-engineer",
            "posted_at": "2024-01-15T10:00:00Z",
        },
        {
            "external_id": "sample-2",
            "title": "Frontend Engineer (React)",
            "title_normalized": "frontend engineer react",
            "company": "StartupXYZ",
            "description": "Join our frontend team building beautiful user interfaces with React and TypeScript. We use Next.js, Tailwind CSS, and modern tooling. 2+ years experience.",
            "city": "New York",
            "country": "US",
            "remote_type": "remote",
            "employment_type": "full_time",
            "seniority": "mid",
            "min_years": 2,
            "max_years": 5,
            "grad_year_min": 2019,
            "grad_year_max": 2022,
            "required_skills": ["React", "TypeScript", "Next.js", "Tailwind CSS", "Git"],
            "preferred_skills": ["GraphQL", "Testing Library", "Storybook", "CI/CD"],
            "salary_min": 120000,
            "salary_max": 170000,
            "currency": "USD",
            "apply_url": "https://startupxyz.example.com/jobs/frontend-engineer",
            "posted_at": "2024-01-14T14:30:00Z",
        },
        {
            "external_id": "sample-3",
            "title": "Data Scientist",
            "title_normalized": "data scientist",
            "company": "DataDriven Co",
            "description": "Looking for a Data Scientist to build ML models for recommendation systems. Python, PyTorch, SQL required. Experience with MLOps and cloud platforms a plus.",
            "city": "Boston",
            "country": "US",
            "remote_type": "hybrid",
            "employment_type": "full_time",
            "seniority": "mid",
            "min_years": 3,
            "max_years": 7,
            "grad_year_min": 2018,
            "grad_year_max": 2021,
            "required_skills": ["Python", "PyTorch", "SQL", "Pandas", "Scikit-learn", "Statistics"],
            "preferred_skills": ["MLOps", "Kubernetes", "AWS", "Spark", "Airflow"],
            "salary_min": 130000,
            "salary_max": 180000,
            "currency": "USD",
            "apply_url": "https://datadriven.example.com/jobs/data-scientist",
            "posted_at": "2024-01-13T09:00:00Z",
        },
        {
            "external_id": "sample-4",
            "title": "DevOps Engineer",
            "title_normalized": "devops engineer",
            "company": "CloudNative Inc",
            "description": "DevOps Engineer needed to manage our Kubernetes clusters and CI/CD pipelines. Terraform, AWS, Docker, Kubernetes expertise required. 4+ years experience.",
            "city": "Austin",
            "country": "US",
            "remote_type": "remote",
            "employment_type": "full_time",
            "seniority": "senior",
            "min_years": 4,
            "max_years": 8,
            "grad_year_min": 2016,
            "grad_year_max": 2020,
            "required_skills": ["Terraform", "AWS", "Kubernetes", "Docker", "GitHub Actions", "Prometheus", "Grafana"],
            "preferred_skills": ["ArgoCD", "Helm", "Istio", "Vault", "Packer"],
            "salary_min": 140000,
            "salary_max": 200000,
            "currency": "USD",
            "apply_url": "https://cloudnative.example.com/jobs/devops-engineer",
            "posted_at": "2024-01-12T11:00:00Z",
        },
        {
            "external_id": "sample-5",
            "title": "Software Engineering Intern",
            "title_normalized": "software engineering intern",
            "company": "BigTech Corp",
            "description": "Summer internship for students pursuing CS or related field. Work on real projects with mentorship. Python, Java, or C++ experience preferred.",
            "city": "Seattle",
            "country": "US",
            "remote_type": "onsite",
            "employment_type": "internship",
            "seniority": "intern",
            "min_years": 0,
            "max_years": 1,
            "grad_year_min": 2024,
            "grad_year_max": 2025,
            "required_skills": ["Python", "Data Structures", "Algorithms", "Git"],
            "preferred_skills": ["Java", "C++", "React", "SQL", "Docker"],
            "salary_min": 7000,
            "salary_max": 9000,
            "currency": "USD",
            "apply_url": "https://bigtech.example.com/jobs/intern",
            "posted_at": "2024-01-10T16:00:00Z",
        },
        # Additional jobs for variety
        {
            "external_id": "sample-6",
            "title": "Backend Engineer (Node.js)",
            "title_normalized": "backend engineer nodejs",
            "company": "APIFirst Inc",
            "description": "Build robust APIs with Node.js, TypeScript, and PostgreSQL. Experience with GraphQL, Redis, and Docker required.",
            "city": "Chicago",
            "country": "US",
            "remote_type": "remote",
            "employment_type": "full_time",
            "seniority": "mid",
            "min_years": 3,
            "max_years": 6,
            "required_skills": ["Node.js", "TypeScript", "PostgreSQL", "GraphQL", "Redis", "Docker"],
            "preferred_skills": ["Kubernetes", "AWS", "Kafka", "Testing"],
            "salary_min": 110000,
            "salary_max": 160000,
            "currency": "USD",
            "apply_url": "https://apifirst.example.com/jobs/backend-engineer",
            "posted_at": "2024-01-11T10:00:00Z",
        },
        {
            "external_id": "sample-7",
            "title": "Machine Learning Engineer",
            "title_normalized": "machine learning engineer",
            "company": "AIStartup",
            "description": "Deploy ML models at scale. Python, TensorFlow/PyTorch, Kubernetes, MLOps experience required.",
            "city": "San Francisco",
            "country": "US",
            "remote_type": "hybrid",
            "employment_type": "full_time",
            "seniority": "senior",
            "min_years": 5,
            "max_years": 10,
            "required_skills": ["Python", "PyTorch", "TensorFlow", "Kubernetes", "MLOps", "Docker"],
            "preferred_skills": ["CUDA", "TensorRT", "ONNX", "KServe", "Prometheus"],
            "salary_min": 160000,
            "salary_max": 250000,
            "currency": "USD",
            "apply_url": "https://aistartup.example.com/jobs/ml-engineer",
            "posted_at": "2024-01-09T13:00:00Z",
        },
        {
            "external_id": "sample-8",
            "title": "Full Stack Engineer",
            "title_normalized": "full stack engineer",
            "company": "ProductCo",
            "description": "Work across the stack with React, Node.js, and PostgreSQL. Build features end-to-end.",
            "city": "Denver",
            "country": "US",
            "remote_type": "remote",
            "employment_type": "full_time",
            "seniority": "mid",
            "min_years": 2,
            "max_years": 5,
            "required_skills": ["React", "Node.js", "PostgreSQL", "TypeScript", "Git"],
            "preferred_skills": ["GraphQL", "Tailwind", "Docker", "CI/CD", "Testing"],
            "salary_min": 100000,
            "salary_max": 150000,
            "currency": "USD",
            "apply_url": "https://productco.example.com/jobs/fullstack",
            "posted_at": "2024-01-08T09:00:00Z",
        },
        {
            "external_id": "sample-9",
            "title": "Mobile Engineer (iOS)",
            "title_normalized": "mobile engineer ios",
            "company": "AppStudio",
            "description": "Build iOS apps with Swift and SwiftUI. Experience with Combine, Core Data, and App Store deployment.",
            "city": "Los Angeles",
            "country": "US",
            "remote_type": "hybrid",
            "employment_type": "full_time",
            "seniority": "mid",
            "min_years": 3,
            "max_years": 6,
            "required_skills": ["Swift", "SwiftUI", "Combine", "Core Data", "Xcode"],
            "preferred_skills": ["UIKit", "Objective-C", "Fastlane", "TestFlight", "CI/CD"],
            "salary_min": 120000,
            "salary_max": 170000,
            "currency": "USD",
            "apply_url": "https://appstudio.example.com/jobs/ios-engineer",
            "posted_at": "2024-01-07T11:00:00Z",
        },
        {
            "external_id": "sample-10",
            "title": "Security Engineer",
            "title_normalized": "security engineer",
            "company": "SecureNet",
            "description": "Application security, penetration testing, and secure code review. CI/CD security integration.",
            "city": "Washington DC",
            "country": "US",
            "remote_type": "remote",
            "employment_type": "full_time",
            "seniority": "senior",
            "min_years": 4,
            "max_years": 8,
            "required_skills": ["Application Security", "Penetration Testing", "OWASP", "SAST", "DAST", "Burp Suite"],
            "preferred_skills": ["Cloud Security", "Kubernetes Security", "Zero Trust", "Compliance", "SOC2"],
            "salary_min": 130000,
            "salary_max": 190000,
            "currency": "USD",
            "apply_url": "https://securenet.example.com/jobs/security-engineer",
            "posted_at": "2024-01-06T14:00:00Z",
        },
    ]

    count = 0
    for job_data in sample_jobs:
        result = await db.execute(
            select(Job).where(Job.source_id == source.id, Job.external_id == job_data["external_id"])
        )
        if not result.scalar_one_or_none():
            job = Job(source_id=source.id, **job_data)
            db.add(job)
            count += 1
    await db.flush()
    logger.info("Sample jobs seeded", count=count)


async def main():
    """Run all seeders."""
    await init_db()
    async with async_session_maker() as db:
        await seed_skills(db)
        await seed_sources(db)
        await seed_demo_user(db)
        await seed_sample_jobs(db)
        await db.commit()
    logger.info("Seeding completed")


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())