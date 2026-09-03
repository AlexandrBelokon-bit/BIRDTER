from .querysets import trending_hashtags


def global_trends(request):
    return {"global_trends": trending_hashtags()}
