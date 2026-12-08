"""Contract regressions across the Pydantic 2 migration."""

import pytest
from pydantic import ValidationError

from api.models import JobType
from api.models.jobs import ProfessionalLevel, SalaryPer
from api.schemas.companies import UpdateCompany
from api.schemas.jobs import CreateJob, JobSalary, UpdateJob

SALARY: dict[str, object] = {"min": 1, "max": 2, "unit": "EUR", "per": list(SalaryPer)[0]}
JOB: dict[str, object] = {
    "company_id": "company",
    "title": "Title",
    "description": "Description",
    "location": "Location",
    "remote": False,
    "type": list(JobType)[0],
    "responsibilities": ["x"],
    "professional_level": list(ProfessionalLevel)[0],
    "salary": SALARY,
    "contact": "Contact",
    "skill_requirements": {},
}


@pytest.mark.parametrize("schema", [UpdateJob, UpdateCompany])
def test__partial_updates_keep_omitted_fields(schema: type[UpdateJob] | type[UpdateCompany]) -> None:
    update = schema()
    assert update.model_dump(exclude_unset=True) == {}
    assert all(value is None for value in update.model_dump().values())


@pytest.mark.parametrize("schema", [CreateJob, UpdateJob])
def test__responsibilities_allow_16_entries_of_512_characters(schema: type[CreateJob] | type[UpdateJob]) -> None:
    data = JOB if schema is CreateJob else {}
    schema.model_validate(data | {"responsibilities": ["x" * 512] * 16})
    with pytest.raises(ValidationError):
        schema.model_validate(data | {"responsibilities": ["x"] * 17})
    with pytest.raises(ValidationError):
        schema.model_validate(data | {"responsibilities": ["x" * 513]})


def test__salary_range_is_checked_and_an_invalid_minimum_is_a_validation_error() -> None:
    with pytest.raises(ValidationError, match="max must be greater than min"):
        JobSalary.model_validate(SALARY | {"min": 5})
    with pytest.raises(ValidationError) as error:
        JobSalary.model_validate(SALARY | {"min": -1})
    assert [e["loc"] for e in error.value.errors()] == [("min",)]
