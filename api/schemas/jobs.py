from typing import Annotated

from pydantic import Field, ValidationInfo, field_validator

from api.models import JobType
from api.models.jobs import ProfessionalLevel, SalaryPer
from api.schemas import BaseModel
from api.schemas.companies import Company

# At most 512 characters per entry; Pydantic 1 applied `max_length` of a list field to its items.
Responsibility = Annotated[str, Field(max_length=512)]


class JobSalary(BaseModel):
    min: int = Field(ge=0, lt=1 << 31, description="Minimum salary")
    max: int = Field(ge=0, lt=1 << 31, description="Maximum salary")
    unit: str = Field(description="Currency unit")
    per: SalaryPer = Field(description="Period of time")

    @field_validator("max")
    @classmethod
    def max_must_be_greater_than_min(cls, v: int, info: ValidationInfo) -> int:
        # `min` is missing when it failed its own validation; that error is reported already.
        if "min" in info.data and v < info.data["min"]:
            raise ValueError("max must be greater than min")
        return v


class Job(BaseModel):
    id: str = Field(description="The job's unique identifier")
    company: Company = Field(description="The company that posted the job")
    title: str = Field(description="The job's title")
    description: str = Field(description="The job's description")
    location: str = Field(description="The job's location")
    remote: bool = Field(description="Whether the job is remote")
    type: JobType = Field(description="The job's type")
    responsibilities: list[str] = Field(description="The job's responsibilities")
    professional_level: ProfessionalLevel = Field(description="The job's professional level")
    salary: JobSalary = Field(description="The job's salary")
    contact: str | None = Field(default=None, description="The job's contact information")
    last_update: int = Field(description="The job's last update timestamp")
    skill_requirements: set[tuple[str, str, int]] = Field(
        description="The job's skill requirements. Each requirement is a tuple of (parent_skill_id, skill_id, level)"
    )


class CreateJob(BaseModel):
    company_id: str = Field(description="The company's unique identifier")
    title: str = Field(max_length=255, description="The job's title")
    description: str = Field(max_length=2000, description="The job's description")
    location: str = Field(max_length=255, description="The job's location")
    remote: bool = Field(description="Whether the job is remote")
    type: JobType = Field(description="The job's type")
    responsibilities: list[Responsibility] = Field(max_length=16, description="The job's responsibilities")
    professional_level: ProfessionalLevel = Field(description="The job's professional level")
    salary: JobSalary = Field(description="The job's salary")
    contact: str = Field(max_length=255, description="The job's contact information")
    skill_requirements: dict[str, int] = Field(description="The job's skill requirements (skill_id -> level)")


class UpdateJob(BaseModel):
    company_id: str | None = Field(default=None, description="The company's unique identifier")
    title: str | None = Field(default=None, max_length=255, description="The job's title")
    description: str | None = Field(default=None, max_length=2000, description="The job's description")
    location: str | None = Field(default=None, max_length=255, description="The job's location")
    remote: bool | None = Field(default=None, description="Whether the job is remote")
    type: JobType | None = Field(default=None, description="The job's type")
    responsibilities: list[Responsibility] | None = Field(
        default=None, max_length=16, description="The job's responsibilities"
    )
    professional_level: ProfessionalLevel | None = Field(default=None, description="The job's professional level")
    salary: JobSalary | None = Field(default=None, description="The job's salary")
    contact: str | None = Field(default=None, max_length=255, description="The job's contact information")
    skill_requirements: dict[str, int] | None = Field(
        default=None, description="The job's skill requirements (skill_id -> level)"
    )
