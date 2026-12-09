from pipeline.base_stage import PipelineStage


class ValidateStage(PipelineStage):
    REQUIRED = {"employee_no", "work_date", "time_in", "time_out", "break_minutes"}

    def __init__(self):
        super().__init__("Validate")

    def execute(self, context):
        header = context.get("header", [])
        missing = sorted(self.REQUIRED - set(header))
        if missing:
            raise ValueError(f"Missing required columns: {', '.join(missing)}")
        context["processed"] = context.get("received", 0)
        return {"missing": missing}
