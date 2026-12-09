from pipeline.acquire import AcquireStage
from pipeline.clean import CleanStage
from pipeline.store import StoreStage
from pipeline.validate import ValidateStage


class PipelineRunner:
    def __init__(self, stages):
        self.stages = stages

    def run(self, context):
        results = []
        for stage in self.stages:
            result = stage.run(context)
            results.append(result)
            if result["status"] == "Failed":
                break
        return results


def build_csv_pipeline(calculator=None):
    return PipelineRunner([
        AcquireStage(),
        ValidateStage(),
        CleanStage(),
        StoreStage(),
    ])
