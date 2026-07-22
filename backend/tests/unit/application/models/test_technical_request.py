import pytest
from app.application.models.technical_request import (
    TechnicalRequestAnalysis,
    TechnicalRequirement,
    TechnicalSpecification,
)
from pydantic import ValidationError


def specification_payload(**overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "name": "Voltage",
        "value": "24",
        "unit": "V",
    }
    payload.update(overrides)
    return payload


def requirement_payload(**overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "product_type": "PLC",
        "quantity": 2.0,
        "unit": "piece",
        "preferred_manufacturer": "Siemens",
        "model_number": "S7-1200",
        "specifications": [specification_payload()],
        "notes": ["Panel mount"],
        "confidence": 0.8,
    }
    payload.update(overrides)
    return payload


def analysis_payload(**overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "summary": "Need one PLC requirement.",
        "requirements": [requirement_payload()],
        "general_constraints": ["IP65 enclosure"],
        "clarifying_questions": ["What delivery date is required?"],
    }
    payload.update(overrides)
    return payload


def assert_has_error_for_field(exc_info: pytest.ExceptionInfo[ValidationError], field: str) -> None:
    assert any(error["loc"] == (field,) for error in exc_info.value.errors())


class TestTechnicalSpecification:
    def test_valid_fields_preserved(self) -> None:
        specification = TechnicalSpecification(name="Voltage", value="24", unit="V")

        assert specification.name == "Voltage"
        assert specification.value == "24"
        assert specification.unit == "V"

    def test_fields_stripped_and_blank_unit_normalized_to_none(self) -> None:
        specification = TechnicalSpecification(
            name="  Voltage  ",
            value="  24  ",
            unit="   ",
        )

        assert specification.name == "Voltage"
        assert specification.value == "24"
        assert specification.unit is None

    def test_unit_none_accepted(self) -> None:
        specification = TechnicalSpecification(name="Voltage", value="24", unit=None)

        assert specification.unit is None

    @pytest.mark.parametrize("field", ["name", "value"])
    def test_blank_required_string_rejected(self, field: str) -> None:
        payload = specification_payload(**{field: "   "})

        with pytest.raises(ValidationError) as exc_info:
            TechnicalSpecification(**payload)

        assert_has_error_for_field(exc_info, field)

    def test_nullable_unit_key_is_still_required(self) -> None:
        with pytest.raises(ValidationError) as exc_info:
            TechnicalSpecification(name="Voltage", value="24")

        assert_has_error_for_field(exc_info, "unit")

    def test_frozen_fields_cannot_be_modified(self) -> None:
        specification = TechnicalSpecification(name="Voltage", value="24", unit="V")

        with pytest.raises(ValidationError):
            specification.name = "Current"


class TestTechnicalRequirement:
    def test_valid_model_created_with_all_fields(self) -> None:
        requirement = TechnicalRequirement(**requirement_payload())

        assert requirement.product_type == "PLC"
        assert requirement.quantity == 2.0
        assert requirement.unit == "piece"
        assert requirement.preferred_manufacturer == "Siemens"
        assert requirement.model_number == "S7-1200"
        assert requirement.specifications[0].name == "Voltage"
        assert requirement.notes == ("Panel mount",)
        assert requirement.confidence == 0.8

    def test_strings_are_normalized_and_collections_become_tuples(self) -> None:
        requirement = TechnicalRequirement(
            **requirement_payload(
                product_type="  PLC  ",
                unit="  piece  ",
                preferred_manufacturer="  Siemens  ",
                model_number="  S7-1200  ",
                specifications=[
                    specification_payload(name="  Voltage  ", value="  24  ", unit="  V  ")
                ],
                notes=["  Panel mount  ", "  Indoor use  "],
            )
        )

        assert requirement.product_type == "PLC"
        assert requirement.unit == "piece"
        assert requirement.preferred_manufacturer == "Siemens"
        assert requirement.model_number == "S7-1200"
        assert isinstance(requirement.specifications, tuple)
        assert requirement.specifications[0].name == "Voltage"
        assert requirement.specifications[0].value == "24"
        assert requirement.specifications[0].unit == "V"
        assert isinstance(requirement.notes, tuple)
        assert requirement.notes == ("Panel mount", "Indoor use")

    def test_blank_optional_strings_become_none(self) -> None:
        requirement = TechnicalRequirement(
            **requirement_payload(
                unit="   ",
                preferred_manufacturer="   ",
                model_number="   ",
            )
        )

        assert requirement.unit is None
        assert requirement.preferred_manufacturer is None
        assert requirement.model_number is None

    def test_quantity_none_accepted(self) -> None:
        requirement = TechnicalRequirement(**requirement_payload(quantity=None))

        assert requirement.quantity is None

    def test_positive_quantity_accepted(self) -> None:
        requirement = TechnicalRequirement(**requirement_payload(quantity=0.5))

        assert requirement.quantity == 0.5

    @pytest.mark.parametrize("quantity", [0.0, -1.0])
    def test_non_positive_quantity_rejected(self, quantity: float) -> None:
        with pytest.raises(ValidationError) as exc_info:
            TechnicalRequirement(**requirement_payload(quantity=quantity))

        assert_has_error_for_field(exc_info, "quantity")

    def test_blank_note_rejected(self) -> None:
        with pytest.raises(ValidationError) as exc_info:
            TechnicalRequirement(**requirement_payload(notes=["valid", "   "]))

        assert_has_error_for_field(exc_info, "notes")

    @pytest.mark.parametrize("confidence", [0.0, 1.0])
    def test_confidence_bounds_accepted(self, confidence: float) -> None:
        requirement = TechnicalRequirement(**requirement_payload(confidence=confidence))

        assert requirement.confidence == confidence

    @pytest.mark.parametrize("confidence", [-0.01, 1.01])
    def test_confidence_out_of_range_rejected(self, confidence: float) -> None:
        with pytest.raises(ValidationError) as exc_info:
            TechnicalRequirement(**requirement_payload(confidence=confidence))

        assert_has_error_for_field(exc_info, "confidence")

    def test_nullable_fields_are_required_in_schema(self) -> None:
        required_fields = set(TechnicalRequirement.model_json_schema()["required"])

        assert required_fields == {
            "product_type",
            "quantity",
            "unit",
            "preferred_manufacturer",
            "model_number",
            "specifications",
            "notes",
            "confidence",
        }

    def test_frozen_fields_cannot_be_modified(self) -> None:
        requirement = TechnicalRequirement(**requirement_payload())

        with pytest.raises(ValidationError):
            requirement.confidence = 0.1


class TestTechnicalRequestAnalysis:
    def test_valid_analysis_created(self) -> None:
        analysis = TechnicalRequestAnalysis(**analysis_payload())

        assert analysis.summary == "Need one PLC requirement."
        assert len(analysis.requirements) == 1
        assert analysis.general_constraints == ("IP65 enclosure",)
        assert analysis.clarifying_questions == ("What delivery date is required?",)

    def test_summary_and_string_collections_are_normalized(self) -> None:
        analysis = TechnicalRequestAnalysis(
            **analysis_payload(
                summary="  Need one PLC requirement.  ",
                general_constraints=["  IP65 enclosure  ", "  CE compliant  "],
                clarifying_questions=["  What delivery date is required?  "],
            )
        )

        assert analysis.summary == "Need one PLC requirement."
        assert isinstance(analysis.requirements, tuple)
        assert isinstance(analysis.general_constraints, tuple)
        assert isinstance(analysis.clarifying_questions, tuple)
        assert analysis.general_constraints == ("IP65 enclosure", "CE compliant")
        assert analysis.clarifying_questions == ("What delivery date is required?",)

    def test_empty_tuples_are_allowed_for_collections(self) -> None:
        analysis = TechnicalRequestAnalysis(
            **analysis_payload(
                requirements=[],
                general_constraints=[],
                clarifying_questions=[],
            )
        )

        assert analysis.requirements == ()
        assert analysis.general_constraints == ()
        assert analysis.clarifying_questions == ()

    def test_blank_summary_rejected(self) -> None:
        with pytest.raises(ValidationError) as exc_info:
            TechnicalRequestAnalysis(**analysis_payload(summary="   "))

        assert_has_error_for_field(exc_info, "summary")

    @pytest.mark.parametrize("field", ["general_constraints", "clarifying_questions"])
    def test_blank_string_item_rejected(self, field: str) -> None:
        with pytest.raises(ValidationError) as exc_info:
            TechnicalRequestAnalysis(**analysis_payload(**{field: ["valid", "   "]}))

        assert_has_error_for_field(exc_info, field)

    def test_all_fields_are_required_in_schema(self) -> None:
        required_fields = set(TechnicalRequestAnalysis.model_json_schema()["required"])

        assert required_fields == {
            "summary",
            "requirements",
            "general_constraints",
            "clarifying_questions",
        }

    def test_frozen_fields_cannot_be_modified(self) -> None:
        analysis = TechnicalRequestAnalysis(**analysis_payload())

        with pytest.raises(ValidationError):
            analysis.summary = "Updated summary"


class TestStructuredOutputRequiredSchema:
    @pytest.mark.parametrize(
        ("model", "required_fields"),
        [
            (TechnicalSpecification, {"name", "value", "unit"}),
            (
                TechnicalRequirement,
                {
                    "product_type",
                    "quantity",
                    "unit",
                    "preferred_manufacturer",
                    "model_number",
                    "specifications",
                    "notes",
                    "confidence",
                },
            ),
            (
                TechnicalRequestAnalysis,
                {
                    "summary",
                    "requirements",
                    "general_constraints",
                    "clarifying_questions",
                },
            ),
        ],
    )
    def test_required_field_names_match_contract(
        self,
        model: type[TechnicalSpecification | TechnicalRequirement | TechnicalRequestAnalysis],
        required_fields: set[str],
    ) -> None:
        schema_required = set(model.model_json_schema()["required"])

        assert schema_required == required_fields
