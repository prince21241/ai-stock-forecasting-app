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

CONTEXT_FEATURE_NAMES: tuple[str, ...] = (
    "spy_rel_5d",
    "spy_rel_20d",
    "qqq_rel_5d",
    "vix_level",
    "vix_change_5d",
    "treasury_10y_change_20d",
    "days_to_earnings",
    "options_iv_proxy",
)


def feature_names(
    include_sentiment: bool,
    include_context: bool = False,
) -> list[str]:
    names = list(PRICE_FEATURE_NAMES)
    if include_sentiment:
        names.extend(SENTIMENT_FEATURE_NAMES)
    if include_context:
        names.extend(CONTEXT_FEATURE_NAMES)
    return names
