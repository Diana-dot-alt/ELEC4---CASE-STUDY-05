from pipeline.base_stage import PipelineStage


class StoreStage(PipelineStage):
    def __init__(self):
        super().__init__("Store")

    def execute(self, context):
        if context.get("db") is None:
            raise ValueError("Database connection is required")
        context["processed"] = context.get("received", 0)
        return {"stored": context["processed"]}
