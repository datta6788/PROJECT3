"""Fictional data aligned with the existing frontend; no external job sources."""
from datetime import UTC, datetime, time, timedelta
from zoneinfo import ZoneInfo

from app.schemas.applications import Application, ApplicationStatus
from app.schemas.jobs import Job
from app.schemas.profile import Profile
from app.schemas.responses import EmployerResponse
from app.schemas.settings import UserSettings

from .memory import MemoryRepository


def seed_repository(now: datetime, zone: ZoneInfo) -> MemoryRepository:
    local_today = now.astimezone(zone).date()

    def at(days: int, hour: int, minute: int = 0) -> datetime:
        day = local_today - timedelta(days=days)
        return datetime.combine(day, time(hour, minute), tzinfo=zone).astimezone(UTC)

    def job(number, title, company, location, source, days, hour, skills, work_mode="Hybrid", job_type="Full-time"):
        return Job(
            id=f"job-{number}", title=title, company=company, location=location,
            type=job_type, work_mode=work_mode, source=source,
            collected_at=at(days, hour, 15 if number % 2 else 40),
            salary="Not disclosed", experience="0-2 years",
            description=f"Fictional {title} listing for {company}. Skills: {', '.join(skills)}. Demo data only.",
            skills=skills,
        )

    jobs = [
        job(1, "Junior Data Analyst", "Northstar Analytics", "Hyderabad", "Company careers", 0, 10, ["Python", "SQL", "Power BI"]),
        job(2, "Backend Developer", "Cedar Labs", "Bengaluru", "ATS feed", 0, 10, ["Python", "FastAPI", "PostgreSQL"], "Remote"),
        job(3, "Machine Learning Intern", "Aster Research", "Hyderabad", "Company careers", 0, 11, ["Python", "Pandas", "Scikit-learn"], job_type="Internship"),
        job(4, "Software Engineer - Graduate", "Mosaic Systems", "Pune", "ATS feed", 0, 12, ["Python", "Git", "REST APIs"]),
        job(5, "Business Intelligence Analyst", "Harbor Data", "Chennai", "Company careers", 0, 12, ["SQL", "Tableau", "Excel"], "On-site"),
        job(6, "Frontend Developer", "Orbit Studio", "Hyderabad", "ATS feed", 0, 13, ["React", "TypeScript", "CSS"]),
        job(7, "Data Engineering Associate", "Pinecone Systems", "Bengaluru", "Company careers", 0, 13, ["SQL", "Python", "ETL"], "Remote"),
        job(8, "Junior Python Developer", "Lumen Tech", "Hyderabad", "ATS feed", 1, 10, ["Python", "Django", "PostgreSQL"]),
        job(9, "Data Science Intern", "Silverline Insights", "Remote", "Company careers", 1, 11, ["Python", "Statistics", "SQL"], "Remote", "Internship"),
        job(10, "Associate Software Engineer", "Maple Works", "Mumbai", "ATS feed", 2, 10, ["JavaScript", "Git", "SQL"]),
    ]
    applications = [
        Application(id="app-1", job_id="job-1", status=ApplicationStatus.APPLIED, created_at=at(0, 11), applied_at=at(0, 11, 25)),
        Application(id="app-2", job_id="job-2", status=ApplicationStatus.PENDING, created_at=at(0, 11), missing_question="What is your expected annual compensation?"),
        Application(id="app-3", job_id="job-3", status=ApplicationStatus.READY, created_at=at(0, 12)),
        Application(id="app-4", job_id="job-4", status=ApplicationStatus.PENDING, created_at=at(0, 13), missing_question="When are you available to start?"),
        Application(id="app-5", job_id="job-8", status=ApplicationStatus.APPLIED, created_at=at(1, 10), applied_at=at(1, 10, 35)),
        Application(id="app-6", job_id="job-10", status=ApplicationStatus.APPLIED, created_at=at(2, 11), applied_at=at(2, 11, 30)),
    ]
    responses = [
        EmployerResponse(
            id="mail-1", application_id="app-1", subject="We received your application",
            sender="Recruitment team - Northstar Analytics", received_at=at(0, 14),
            body="Thank you for applying. This is a fictional demo email, not a real employer message.",
        ),
        EmployerResponse(
            id="mail-2", application_id="app-5", subject="Next steps in your application",
            sender="Talent team - Lumen Tech", received_at=at(1, 14),
            body="We would like to discuss next steps. This is a fictional demo email, not a real employer message.",
        ),
    ]
    return MemoryRepository(jobs, applications, responses, Profile(), UserSettings())
