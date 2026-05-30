from fastapi import Query


class FilterParams:
    def __init__(
        self,
        year_start: int = Query(default=2010, ge=2010, le=2022),
        year_end: int = Query(default=2022, ge=2010, le=2022),
        departments: list[str] = Query(default=[]),
        municipalities: list[str] = Query(default=[]),
        genders: list[str] = Query(default=[]),
        zones: list[str] = Query(default=[]),
        strata: list[str] = Query(default=[]),
        school_types: list[str] = Query(default=[]),
    ):
        self.year_start = year_start
        self.year_end = year_end
        self.departments = departments
        self.municipalities = municipalities
        self.genders = genders
        self.zones = zones
        self.strata = strata
        self.school_types = school_types

    def to_where(self) -> str:
        from backend.db import build_where
        return build_where(
            self.year_start, self.year_end,
            self.departments, self.municipalities,
            self.genders, self.zones,
            self.strata, self.school_types,
        )
