from pipeline.base_stage import PipelineStage


class ProcessPayrollStage(PipelineStage):
    def __init__(self, calculator):
        super().__init__("Process")
        self.calculator = calculator

    def execute(self, context):
        context["processed"] = context.get("received", 0)
        return {"processed": context["processed"]}
