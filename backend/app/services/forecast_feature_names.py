PRICE_FEATURE_NAMES: tuple[str, ...] = (
    "prev_return",
    "momentum_5d",
    "momentum_20d",
    "volatility_5d",
    "volatility_20d",
    "sma_ratio_5d",
    "sma_ratio_20d",
    "daily_range",
    "volume_ratio",
)

SENTIMENT_FEATURE_NAMES: tuple[str, ...] = (
    "sentiment_1d",
    "sentiment_3d",
    "sentiment_7d",
    "article_count_7d",
    "relevance_7d",
)


def feature_names(include_sentiment: bool) -> list[str]:
    names = list(PRICE_FEATURE_NAMES)
    if include_sentiment:
        names.extend(SENTIMENT_FEATURE_NAMES)
    return names
