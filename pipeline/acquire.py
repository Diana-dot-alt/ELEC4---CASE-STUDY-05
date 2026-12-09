from pipeline.base_stage import PipelineStage


class AcquireStage(PipelineStage):
    def __init__(self):
        super().__init__("Acquire")

    def execute(self, context):
        if not context.get("text"):
            raise ValueError("No uploaded CSV content")
        context["processed"] = len(context["text"].splitlines())
        return {"received": context["received"], "processed": context["processed"]}
