from pipeline.base_stage import PipelineStage


class CleanStage(PipelineStage):
    def __init__(self):
        super().__init__("Clean")

    def execute(self, context):
        context["cleaned"] = [
            {key: str(value).strip() for key, value in row.items()}
            for row in context.get("rows", [])
        ]
        context["processed"] = len(context["cleaned"])
        return {"cleaned": context["cleaned"]}
