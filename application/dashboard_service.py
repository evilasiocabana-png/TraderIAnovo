from core.real_account_sizing import basket_target as account_basket_target
from core.execution_log_storage import execution_log_path
"""Servico de aplicacao para dados do dashboard."""

from dataclasses import asdict, dataclass, field, fields as dataclass_fields, replace
from datetime import datetime, timedelta, timezone
import hashlib
import importlib
import json
import math
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
from typing import Any, Iterator
import warnings
from application.learning_observer import observe_plans
from application.model30_learning import is_model30


_MT5_EXECUTION_LOG_CACHE_LOCK = threading.Lock()
_MT5_EXECUTION_LOG_CACHE: dict[str, tuple[int, list[dict[str, Any]]]] = {}
_MODEL15_RUNTIME_STATE_PATH = Path(".traderia") / "model15_runtime_state.json"
_MODEL16_RUNTIME_STATE_PATH = Path(".traderia") / "model16_runtime_state.json"
_MT5_TRADE_AUDIT_SNAPSHOT_PATH = (
    Path(".traderia") / "runtime" / "mt5_trade_audit_report.json"
)

from application.configuration_service import (
    ConfigurationData,
    ConfigurationService,
)
from application.lab_operational_model_service import (
    FIXED_EXIT_POLICY as LAB_FIXED_EXIT_POLICY,
    LabOperationalDecision,
    LabOperationalModelService,
    OFFICIAL_ALPHA_MODEL_IDS,
    MODEL_2_ID as MT5_OPERATIONAL_MODEL_2,
    MODEL_3_ID as MT5_HISTORICAL_MODEL_3,
    MODEL_4_ID as MT5_OPERATIONAL_MODEL_4,
    MODEL_5_ID as MT5_OPERATIONAL_MODEL_5,
    MODEL_8_ID as MT5_HISTORICAL_MODEL_8,
    MODEL_9_ID as MT5_HISTORICAL_MODEL_9,
    MODEL_10_ID as MT5_HISTORICAL_MODEL_10,
    MODEL_22_ID as MT5_HISTORICAL_MODEL_22,
)
from application.model6_original_trend_momentum import (
    MODEL_6_ALPHA_ID,
    MODEL_6_ALPHA_VERSION,
    MODEL_6_ATR_STOP_FACTOR,
    MODEL_6_BETA_ID,
    MODEL_6_BETA_VERSION,
    MODEL_6_CANDLES,
    MODEL_6_EXIT_POLICY,
    MODEL_6_CONFIDENCE,
    MODEL_6_ID as MT5_HISTORICAL_MODEL_6,
    MODEL_6_LEGACY_ID,
    MODEL_6_MINIMUM_DISTANCE_PERCENT,
    MODEL_6_RISK_REWARD,
    MODEL_6_TIMEFRAME,
    original_trend_momentum_configuration,
    original_trend_momentum_parameters,
)
from application.model7_trend_momentum_dynamic import (
    MODEL_7_ALPHA_ID,
    MODEL_7_ALPHA_VERSION,
    MODEL_7_BETA_ID,
    MODEL_7_BETA_MODE,
    MODEL_7_BETA_VERSION,
    MODEL_7_CANDLES,
    MODEL_7_CONFIDENCE,
    MODEL_7_EXIT_POLICY,
    MODEL_7_ID as MT5_HISTORICAL_MODEL_7,
    MODEL_7_RISK_REWARD,
    MODEL_7_TIMEFRAME,
    model7_trend_momentum_parameters,
)
from application.model3_all_forex_winners import (
    MODEL_3_ID as MT5_HISTORICAL_ALL_FOREX_MODEL_3,
)
from application.model3_xau_m5_rsi50_flip import (
    MODEL_3_ALPHA_ID,
    MODEL_3_ALPHA_VERSION,
    MODEL_3_BETA_ID,
    MODEL_3_BETA_MODE,
    MODEL_3_BETA_VERSION,
    MODEL_3_ID as MT5_OPERATIONAL_MODEL_3,
    MODEL_3_STOP_MANAGEMENT,
    MODEL_3_SYMBOL,
    MODEL_3_TIMEFRAME,
    Model3EntryDecision,
    evaluate_model3_entry,
    model3_parameters,
)
from application.model6_lab_forex_expansion import (
    MODEL_6_ID as MT5_OPERATIONAL_MODEL_6,
)
from application.model7_lab_alternative_markets import (
    MODEL_7_ID as MT5_OPERATIONAL_MODEL_7,
)
from application.model8_xau_m5_sma_rsi_reentry import (
    MODEL_8_ALPHA_ID,
    MODEL_8_ALPHA_VERSION,
    MODEL_8_BETA_ID,
    MODEL_8_BETA_VERSION,
    MODEL_8_ID as MT5_OPERATIONAL_MODEL_8,
    MODEL_8_STOP_MANAGEMENT,
    MODEL_8_SYMBOL,
    MODEL_8_TIMEFRAME,
    Model8EntryDecision,
    evaluate_model8_entry,
    evaluate_model8_native_entry,
    load_model8_runtime_state,
    model8_parameters,
    update_model8_runtime_state,
)
from application.model23_basket_accumulator import (
    MODEL_23_ALPHA_ID,
    MODEL_23_ALPHA_VERSION,
    MODEL_23_BETA_ID,
    MODEL_23_BETA_VERSION,
    MODEL_23_ENTRY_SOURCE,
    MODEL_23_EXIT_POLICY,
    MODEL_23_FULL_EXIT_USD,
    MODEL_23_ID as MT5_OPERATIONAL_MODEL_23,
    Model23BasketManager,
    is_model23,
    model23_entry_gate,
    model23_variant_id,
    model23_entry_type,
)
from application.model29_basket_accumulator import (
    MODEL_29_ALPHA_ID, MODEL_29_ALPHA_VERSION, MODEL_29_BETA_ID,
    MODEL_29_BETA_VERSION, MODEL_29_ENTRY_SOURCE, MODEL_29_EXIT_POLICY,
    MODEL_29_FULL_EXIT_USD, MODEL_29_ID as MT5_OPERATIONAL_MODEL_29,
    Model29BasketManager, is_model29, model29_entry_gate,
    model29_variant_id, model29_entry_type,
)
from application.model23_pattern_filter import (
    MODEL_23_PATTERN_FILTER_MODE,
    M23PatternFilterService,
)
from application.model23_source_context import M23SourceContextBuilder
from application.model23_additional_filters import load_catalog, evaluate_additional_filters
_MODEL23_PATTERN_FILTER_SERVICE = M23PatternFilterService()
_MODEL23_SOURCE_CONTEXT = M23SourceContextBuilder()
MODEL_29_PATTERN_FILTER_MODE = MODEL_23_PATTERN_FILTER_MODE
_MODEL29_PATTERN_FILTER_SERVICE = M23PatternFilterService(
    Path(__file__).resolve().parents[1] / "config/m29_pattern_filter.json"
)
_MODEL29_SOURCE_CONTEXT = M23SourceContextBuilder()
from application.model24_xau_basket import (
    MODEL_24_ALPHA_ID,
    MODEL_24_ALPHA_VERSION,
    MODEL_24_BETA_ID,
    MODEL_24_BETA_VERSION,
    MODEL_24_ENTRY_SOURCE,
    MODEL_24_EXIT_POLICY,
    MODEL_24_DISTANCE_ATR_MIN,
    MODEL_24_FULL_EXIT_USD,
    MODEL_24_CONTINUATION_VOLUME,
    MODEL_24_INITIAL_VOLUME,
    MODEL_24_LATERALIZATION_VOLUME,
    MODEL_24_REENTRY_VOLUME,
    MODEL_24_RUNTIME_SOURCE,
    MODEL_24_SETUP,
    MODEL_24_SETUP_CONTRACT_FINGERPRINT,
    MODEL_24_SETUP_CONTRACT_VERSION,
    MODEL_24_ID as MT5_OPERATIONAL_MODEL_24,
    MODEL_24_SOURCE_MODEL_IDS,
    Model24BasketManager,
    evaluate_model24_continuation,
    evaluate_model24_pending_reentry,
    evaluate_model24_reentry_opportunity,
    evaluate_model24_rsi50_market_entry,
    is_model24,
    mark_model24_continuation_accepted,
    mark_model24_initial_target_armed,
    mark_model24_market_entry_accepted,
    model24_continuation_watch,
    model24_market_entry_role,
)
from application.model25_multi_asset_rsi50_basket import (
    MODEL_25_ALPHA_ID,
    MODEL_25_ALPHA_VERSION,
    MODEL_25_BETA_ID,
    MODEL_25_BETA_VERSION,
    MODEL_25_CONTRACT_FINGERPRINT,
    MODEL_25_CONTRACT_VERSION,
    MODEL_25_ENTRY_SOURCE,
    MODEL_25_EXIT_POLICY,
    MODEL_25_FULL_EXIT_USD,
    MODEL_25_ID as MT5_OPERATIONAL_MODEL_25,
    MODEL_25_INITIAL_VOLUME,
    MODEL_25_REENTRY_VOLUME,
    MODEL_25_SOURCE_MODEL_IDS,
    MODEL_25_SYMBOLS,
    MODEL_25_TIMEFRAME,
    Model25BasketManager,
    is_model25,
    model25_variant_id,
)
from application.model26_xau_m5_smart_money import (
    MODEL_26_ALPHA_ID,
    MODEL_26_ALPHA_VERSION,
    MODEL_26_BETA_ID,
    MODEL_26_BETA_VERSION,
    MODEL_26_CONTRACT_FINGERPRINT,
    MODEL_26_CONTRACT_VERSION,
    MODEL_26_ID as MT5_OPERATIONAL_MODEL_26,
    MODEL_26_MIN_RISK_REWARD,
    MODEL_26_SOURCE,
    MODEL_26_STOP_MANAGEMENT,
    MODEL_26_SYMBOL,
    MODEL_26_TIMEFRAME,
    Model26Decision,
    evaluate_model26_entry,
    evaluate_model26_entries,
    model26_parameters,
    update_model26_exhaustion_state,
)
from application.model27_mirror_m26 import (
    MODEL_27_ALPHA_ID,
    MODEL_27_ALPHA_VERSION,
    MODEL_27_BETA_ID,
    MODEL_27_BETA_VERSION,
    MODEL_27_CONTRACT_VERSION,
    MODEL_27_ID as MT5_OPERATIONAL_MODEL_27,
    MODEL_27_SOURCE,
    MODEL_27_STOP_MANAGEMENT,
    MODEL_27_SYMBOL,
    MODEL_27_TIMEFRAME,
    MODEL_27_VOLUME,
    mirror_model26_geometry,
    mirror_model26_order_type,
    model27_parameters,
)
from application.model28_context_sync import validate_model28_context
from application.model28_pattern_miner_shadow import (
    MODEL_28_ALPHA_ID,
    MODEL_28_BETA_ID,
    MODEL_28_COMMENT,
    MODEL_28_STOP_MANAGEMENT,
    MODEL_28_SYMBOL,
    MODEL_28_TIMEFRAME,
    MODEL_28_VOLUME,
    Model28LiveSelection,
    Model28ShadowRuntime,
    model28_parameters,
)
from application.model28_forward_validation_service import (
    Model28ForwardValidationService,
)
from replay.pattern_miner.operational import (
    MODEL_28_CONTRACT_VERSION,
    MODEL_28_ID as MT5_OPERATIONAL_MODEL_28,
    MODEL_28_SOURCE,
)
from application.xau_m5_sma_rsi_model_family import (
    MODEL_9_ID as MT5_OPERATIONAL_MODEL_9,
    MODEL_10_ID as MT5_OPERATIONAL_MODEL_10,
    MODEL_11_ID as MT5_OPERATIONAL_MODEL_11,
    MODEL_12_ID as MT5_OPERATIONAL_MODEL_12,
    MODEL_18_ID as MT5_OPERATIONAL_MODEL_18,
    MODEL_19_ID as MT5_OPERATIONAL_MODEL_19,
    MODEL_20_ID as MT5_OPERATIONAL_MODEL_20,
    MODEL_21_ID as MT5_OPERATIONAL_MODEL_21,
    MODEL_22_ID as MT5_OPERATIONAL_MODEL_22,
    XAU_IMPROVED_REENTRY_MODEL_IDS,
    XAU_POSITION_MANAGEMENT_MODEL_IDS as XAU_TREND_FILTER_MODEL_IDS,
    evaluate_xau_trend_filter_entry,
    evaluate_xau_native_trend_filter_entry,
    trend_filter_spec,
    xau_reentry_target,
    xau_trend_filter_parameters,
)
from application.model15_xau_m5_breakout import (
    MODEL_15_ALPHA_ID,
    MODEL_15_ALPHA_VERSION,
    MODEL_15_BETA_ID,
    MODEL_15_BETA_VERSION,
    MODEL_15_ID as MT5_HISTORICAL_XAU_MODEL_15,
    MODEL_15_PIP_SIZE,
    MODEL_15_STOP_MANAGEMENT,
    MODEL_15_SYMBOL,
    MODEL_15_TIMEFRAME,
    Model15EntryDecision,
    evaluate_model15_entry,
    model15_stop_management_parameters,
)
from application.model16_xau_m5_price_ema_breakout import (
    MODEL_16_ALPHA_ID,
    MODEL_16_ALPHA_VERSION,
    MODEL_16_BETA_ID,
    MODEL_16_BETA_VERSION,
    MODEL_16_ID as MT5_HISTORICAL_XAU_MODEL_16,
    MODEL_16_PIP_SIZE,
    MODEL_16_STOP_MANAGEMENT,
    MODEL_16_SYMBOL,
    MODEL_16_TIMEFRAME,
    Model16EntryDecision,
    evaluate_model16_entry,
    model16_stop_management_parameters,
)
from application.dynamic_exit_model_family import (
    DYNAMIC_EXIT_BETA_MODE,
    DYNAMIC_EXIT_MODEL_IDS,
    DYNAMIC_EXIT_POLICY,
    MODEL_8_ID as MT5_HISTORICAL_DYNAMIC_MODEL_8,
    MODEL_9_ID as MT5_HISTORICAL_DYNAMIC_MODEL_9,
    MODEL_10_ID as MT5_HISTORICAL_DYNAMIC_MODEL_10,
    MODEL_11_ID as MT5_HISTORICAL_DYNAMIC_MODEL_11,
    MODEL_12_ID as MT5_HISTORICAL_DYNAMIC_MODEL_12,
    MODEL_13_ID as MT5_HISTORICAL_DYNAMIC_MODEL_13,
    MODEL_14_ID as MT5_HISTORICAL_DYNAMIC_MODEL_14,
    dynamic_exit_model_spec,
    dynamic_exit_parameters,
    dynamic_exit_source_model,
)
from application.forex_m5_sma_rsi_model_family import (
    MODEL_13_ID as MT5_OPERATIONAL_MODEL_13,
    MODEL_14_ID as MT5_OPERATIONAL_MODEL_14,
    MODEL_15_ID as MT5_OPERATIONAL_MODEL_15,
    MODEL_16_ID as MT5_OPERATIONAL_MODEL_16,
    MODEL_17_ID as MT5_OPERATIONAL_MODEL_17,
    FOREX_SMA_RSI_POSITION_MANAGEMENT_MODEL_IDS as FOREX_SMA_RSI_MODEL_IDS,
    FOREX_SMA_RSI_PAIRS,
    FOREX_SMA_RSI_TIMEFRAME,
    evaluate_forex_sma_rsi_entry,
    evaluate_forex_native_sma_rsi_entry,
    forex_sma_rsi_parameters,
    forex_sma_rsi_spec,
    load_forex_sma_rsi_runtime_state,
)
from application.mt5_native_m5_indicators import (
    load_native_m5_indicator_snapshot,
    load_native_m5_indicator_snapshots,
)
from application.mt5_position_profit_peak_store import (
    MT5PositionProfitPeak,
    MT5PositionProfitPeakStore,
)
from application.operational_indicator_window import (
    OPERATIONAL_INDICATOR_CLOSED_CANDLES,
    OPERATIONAL_INDICATOR_RAW_CANDLES,
    OPERATIONAL_INDICATOR_SOURCE,
)
from application.cost_manager import CostManager
from application.data_readiness_gate_log import (
    DataReadinessGateLog,
    DataReadinessGateLogger,
    InMemoryDataReadinessGateLogger,
)
from application.demo_execution_service import (
    DemoExecutionAuditRecord,
    DemoExecutionPolicy,
    DemoExecutionService,
)
from application.dashboard_view_model import (
    DASHBOARD_VIEW_MODEL_CONTRACT_VERSION,
    DashboardLiveHistoryViewModel,
    DashboardLiveResearchStatusViewModel,
    DashboardLiveSessionSummaryViewModel,
    DashboardLiveSignalQualityViewModel,
    DashboardMT5CandleViewModel,
    DashboardMT5ConnectionDiagnosticViewModel,
    DashboardMT5DiagnosticStepViewModel,
    DashboardMT5HeuristicResearchRowViewModel,
    DashboardMT5HeuristicResearchViewModel,
    DashboardMT5LabReplayProofViewModel,
    DashboardMT5LabReplayTradeViewModel,
    DashboardMT5ScenarioViewModel,
    DashboardMT5SetupSuggestionViewModel,
    DashboardMT5AlphaResearchReportViewModel,
    DashboardMT5ForexSignalRowViewModel,
    DashboardMT5ForexSignalViewModel,
    DashboardMT5MarketDataViewModel,
    DashboardMT5TradeAuditRowViewModel,
    DashboardMT5TradeAuditViewModel,
    DashboardDemoRobotAuditViewModel,
    DashboardDemoRobotRejectionStepViewModel,
    DashboardDemoRobotViewModel,
    DashboardReplayStatusViewModel,
    DashboardResearchStatusViewModel,
    DashboardSafetyStatusViewModel,
    DashboardSystemStatusViewModel,
    DashboardTimeframeCandidateViewModel,
    DashboardTimeframeOptimizationViewModel,
    DashboardViewModel,
    format_dashboard_timestamp,
)
from application.live_research_service import (
    LiveResearchData,
    LiveResearchService,
    LiveResearchSignalQuality,
    LiveResearchSessionSummary,
    LiveResearchSnapshotRecord,
)
from application.market_service import MarketService
from application.multi_ea_trading_lab_use_case import MultiEATradingLabUseCase
from application.mt5_market_data_service import (
    MT5ConnectionDiagnostic,
    MT5DashboardMarketData,
    MT5ForexSignalDashboard,
    MT5ForexSignalRow,
    MT5MarketDataService,
    SUPPORTED_MT5_SYMBOLS,
)
from application.price_action_simple_model import (
    PriceActionInput,
    PriceActionSimpleModel,
)


ENTRY_FILTER_MIN_NV_MINUS_V = 0.02
ENTRY_FILTER_MIN_SAMPLE_SIZE = 300
ENTRY_FILTER_MAX_RULES = 2
ENTRY_FILTER_ADX_LOW_THRESHOLD = 20.0
ENTRY_FILTER_SUPPORTED_INDICATORS = {
    "ADX baixo",
    "ATR em queda",
    "ATR subindo",
    "Momentum contra",
    "MACD hist divergente",
}
MT5_OPERATIONAL_MODEL_1 = "MODELO_1_ALPHA_ATUAL"
MT5_OPERATIONAL_MODEL_ALL = "TODOS_MODELOS"
MT5_OPERATIONAL_MODEL_CUSTOM = "MODELOS_SELECIONADOS"
MT5_OPERATIONAL_MODEL_WITH_23 = "MODELOS_SELECIONADOS_COM_M23"
MT5_OPERATIONAL_MODEL_WITH_24 = "MODELOS_SELECIONADOS_COM_M24"
MT5_OPERATIONAL_MODEL_8_TO_22 = "MODELOS_8_A_22"
MT5_OPERATIONAL_MODEL_8_TO_17 = MT5_OPERATIONAL_MODEL_8_TO_22
MT5_OPERATIONAL_MODEL_6_ENABLED = True
MT5_OPERATIONAL_MODEL_7_ENABLED = True
MT5_LAB_OPERATIONAL_MODELS = {
    MT5_OPERATIONAL_MODEL_2,
    MT5_OPERATIONAL_MODEL_4,
    MT5_OPERATIONAL_MODEL_5,
}
MT5_SCOPED_M1_OPERATIONAL_MODELS = {
    MT5_OPERATIONAL_MODEL_6,
    MT5_OPERATIONAL_MODEL_7,
}
MT5_DYNAMIC_EXIT_OPERATIONAL_MODELS = set(DYNAMIC_EXIT_MODEL_IDS)
MT5_CUSTOM_OPERATIONAL_MODELS = {
    MT5_OPERATIONAL_MODEL_3,
    MT5_OPERATIONAL_MODEL_8,
    MT5_OPERATIONAL_MODEL_9,
    MT5_OPERATIONAL_MODEL_10,
    MT5_OPERATIONAL_MODEL_11,
    MT5_OPERATIONAL_MODEL_12,
    MT5_OPERATIONAL_MODEL_13,
    MT5_OPERATIONAL_MODEL_14,
    MT5_OPERATIONAL_MODEL_15,
    MT5_OPERATIONAL_MODEL_16,
    MT5_OPERATIONAL_MODEL_17,
    MT5_OPERATIONAL_MODEL_18,
    MT5_OPERATIONAL_MODEL_19,
    MT5_OPERATIONAL_MODEL_20,
    MT5_OPERATIONAL_MODEL_21,
    MT5_OPERATIONAL_MODEL_22,
    MT5_OPERATIONAL_MODEL_26,
    MT5_OPERATIONAL_MODEL_27,
    MT5_OPERATIONAL_MODEL_28,
}
MT5_ACTIVE_SOURCE_MODEL_IDS = (
    MT5_OPERATIONAL_MODEL_1,
    MT5_OPERATIONAL_MODEL_2,
    MT5_OPERATIONAL_MODEL_5,
    MT5_OPERATIONAL_MODEL_7,
    MT5_OPERATIONAL_MODEL_8,
    MT5_OPERATIONAL_MODEL_10,
    MT5_OPERATIONAL_MODEL_16,
    MT5_OPERATIONAL_MODEL_17,
    MT5_OPERATIONAL_MODEL_18,
    MT5_OPERATIONAL_MODEL_19,
    MT5_OPERATIONAL_MODEL_20,
    MT5_OPERATIONAL_MODEL_21,
    MT5_OPERATIONAL_MODEL_22,
    MT5_OPERATIONAL_MODEL_26,
    MT5_OPERATIONAL_MODEL_27,
    MT5_OPERATIONAL_MODEL_28,
)
MT5_MODEL_23_RETIRED_SOURCE_MODEL_IDS = (
    MT5_OPERATIONAL_MODEL_3,
    MT5_OPERATIONAL_MODEL_4,
    MT5_OPERATIONAL_MODEL_6,
    MT5_OPERATIONAL_MODEL_9,
    MT5_OPERATIONAL_MODEL_11,
    MT5_OPERATIONAL_MODEL_12,
    MT5_OPERATIONAL_MODEL_13,
    MT5_OPERATIONAL_MODEL_14,
    MT5_OPERATIONAL_MODEL_15,
)
MT5_MODEL_23_EXCLUDED_SOURCE_MODEL_IDS = (
    MT5_OPERATIONAL_MODEL_16,
    MT5_OPERATIONAL_MODEL_17,
    MT5_OPERATIONAL_MODEL_19,
    MT5_OPERATIONAL_MODEL_21,
    MT5_OPERATIONAL_MODEL_22,
    MT5_OPERATIONAL_MODEL_26,
    MT5_OPERATIONAL_MODEL_27,
    MT5_OPERATIONAL_MODEL_28,
)
# O M23 acompanha somente o subconjunto autorizado para a cesta.
MT5_MODEL_23_SOURCE_MODEL_IDS = tuple(
    model
    for model in MT5_ACTIVE_SOURCE_MODEL_IDS
    if model not in MT5_MODEL_23_EXCLUDED_SOURCE_MODEL_IDS
)
MT5_MODEL_29_SOURCE_MODEL_IDS = (
    MT5_OPERATIONAL_MODEL_1,
    MT5_OPERATIONAL_MODEL_2,
    MT5_OPERATIONAL_MODEL_5,
    MT5_OPERATIONAL_MODEL_7,
    MT5_OPERATIONAL_MODEL_8,
    MT5_OPERATIONAL_MODEL_10,
    MT5_OPERATIONAL_MODEL_18,
    MT5_OPERATIONAL_MODEL_20,
)
MT5_MODEL_24_SOURCE_MODEL_IDS = MODEL_24_SOURCE_MODEL_IDS
MT5_MODEL_25_SOURCE_MODEL_IDS = MODEL_25_SOURCE_MODEL_IDS
MT5_OPERATIONAL_MODEL_IDS = (
    *MT5_ACTIVE_SOURCE_MODEL_IDS,
    MT5_OPERATIONAL_MODEL_23,
    MT5_OPERATIONAL_MODEL_29,
)
MT5_SELECTABLE_OPERATIONAL_MODEL_IDS = (
    *MT5_OPERATIONAL_MODEL_IDS,
)
MT5_OPERATIONAL_MODEL_8_TO_22_IDS = (
    MT5_OPERATIONAL_MODEL_8,
    MT5_OPERATIONAL_MODEL_10,
    MT5_OPERATIONAL_MODEL_16,
    MT5_OPERATIONAL_MODEL_17,
    MT5_OPERATIONAL_MODEL_18,
    MT5_OPERATIONAL_MODEL_19,
    MT5_OPERATIONAL_MODEL_20,
    MT5_OPERATIONAL_MODEL_21,
    MT5_OPERATIONAL_MODEL_22,
)
MT5_OPERATIONAL_MODEL_8_TO_17_IDS = MT5_OPERATIONAL_MODEL_8_TO_22_IDS
MT5_OPERATIONAL_MODEL_BY_NUMBER = {
    1: MT5_OPERATIONAL_MODEL_1,
    2: MT5_OPERATIONAL_MODEL_2,
    3: MT5_OPERATIONAL_MODEL_3,
    4: MT5_OPERATIONAL_MODEL_4,
    5: MT5_OPERATIONAL_MODEL_5,
    6: MT5_OPERATIONAL_MODEL_6,
    7: MT5_OPERATIONAL_MODEL_7,
    8: MT5_OPERATIONAL_MODEL_8,
    9: MT5_OPERATIONAL_MODEL_9,
    10: MT5_OPERATIONAL_MODEL_10,
    11: MT5_OPERATIONAL_MODEL_11,
    12: MT5_OPERATIONAL_MODEL_12,
    13: MT5_OPERATIONAL_MODEL_13,
    14: MT5_OPERATIONAL_MODEL_14,
    15: MT5_OPERATIONAL_MODEL_15,
    16: MT5_OPERATIONAL_MODEL_16,
    17: MT5_OPERATIONAL_MODEL_17,
    18: MT5_OPERATIONAL_MODEL_18,
    19: MT5_OPERATIONAL_MODEL_19,
    20: MT5_OPERATIONAL_MODEL_20,
    21: MT5_OPERATIONAL_MODEL_21,
    22: MT5_OPERATIONAL_MODEL_22,
    23: MT5_OPERATIONAL_MODEL_23,
    29: MT5_OPERATIONAL_MODEL_29,
    24: MT5_OPERATIONAL_MODEL_24,
    25: MT5_OPERATIONAL_MODEL_25,
    26: MT5_OPERATIONAL_MODEL_26,
    27: MT5_OPERATIONAL_MODEL_27,
    28: MT5_OPERATIONAL_MODEL_28,
}
MT5_RETIRED_OPERATIONAL_MODEL_IDS = (
    MT5_OPERATIONAL_MODEL_3,
    MT5_OPERATIONAL_MODEL_4,
    MT5_OPERATIONAL_MODEL_6,
    MT5_OPERATIONAL_MODEL_9,
    MT5_OPERATIONAL_MODEL_11,
    MT5_OPERATIONAL_MODEL_12,
    MT5_OPERATIONAL_MODEL_13,
    MT5_OPERATIONAL_MODEL_14,
    MT5_OPERATIONAL_MODEL_15,
    MT5_HISTORICAL_MODEL_3,
    MT5_HISTORICAL_ALL_FOREX_MODEL_3,
    MT5_HISTORICAL_MODEL_8,
    MT5_HISTORICAL_MODEL_9,
    MT5_HISTORICAL_MODEL_10,
    MT5_HISTORICAL_DYNAMIC_MODEL_8,
    MT5_HISTORICAL_DYNAMIC_MODEL_9,
    MT5_HISTORICAL_DYNAMIC_MODEL_10,
    MT5_HISTORICAL_DYNAMIC_MODEL_11,
    MT5_HISTORICAL_DYNAMIC_MODEL_12,
    MT5_HISTORICAL_DYNAMIC_MODEL_13,
    MT5_HISTORICAL_DYNAMIC_MODEL_14,
    MT5_HISTORICAL_XAU_MODEL_15,
    MT5_HISTORICAL_XAU_MODEL_16,
    *OFFICIAL_ALPHA_MODEL_IDS,
    MT5_HISTORICAL_MODEL_22,
)
LEGACY_MT5_OPERATIONAL_MODELS = {
    "MODELO_2_ESPELHO_BETA2_RR1": MT5_OPERATIONAL_MODEL_2,
    "MODELO_4_ESPELHO_M1": MT5_OPERATIONAL_MODEL_4,
    "MODELO_5_PRICE_ACTION": MT5_OPERATIONAL_MODEL_5,
    "MODELO_5_PESQUISA_CONSOLIDADO": MT5_OPERATIONAL_MODEL_5,
    MODEL_6_LEGACY_ID: MT5_OPERATIONAL_MODEL_6,
    MT5_HISTORICAL_MODEL_6: MT5_OPERATIONAL_MODEL_6,
    MT5_HISTORICAL_MODEL_7: MT5_OPERATIONAL_MODEL_7,
    "MODELOS_8_A_17": MT5_OPERATIONAL_MODEL_8_TO_22,
}
MT5_OPERATIONAL_MODEL_5_ENTRY_TIMEFRAME = "M5"
MT5_RR3_MIN_SAMPLE_SIZE = 150
MT5_RR3_MIN_PROFIT_FACTOR = 1.20
MT5_RR3_MIN_CONFIDENCE = 0.50
MT5_RR3_MIN_SCORE = 0.60
from application.dynamic_exit_market_state_service import (
    DynamicExitMarketStateClassifier,
)
from application.dynamic_exit_recommendation_service import (
    DynamicExitRecommendationEngine,
)
from application.dynamic_exit_simulation_service import (
    DynamicExitSimulationService,
)
from application.dynamic_exit_demo_sl_execution_service import (
    DynamicExitDemoSLExecutionService,
)
from application.forex_mt5_service import ForexMT5Service
from application.mt5_visual_signal_exporter import (
    MT5VisualSignalExportResult,
    MT5VisualSignalExporter,
)
from application.mt5_demo_robot_service import (
    MT5DemoRobotService,
    MT5DemoRobotSignal,
    MT5DemoTradePlan,
)
from application.position_manager_service import PositionManagerService, PositionTradePlan
from application.paper_trading_service import PaperTradingReport
from application.paper_trading_service import PaperTradingService
from application.regime_service import RegimeData, RegimeService
from domain.candle import Candle
from domain.market_universe import (
    MODEL_1_FOREX_PAIRS,
    MODEL_6_FOREX_EXPANSION_PAIRS,
    MODEL_7_ALTERNATIVE_MARKETS,
    MT5_RESEARCH_MARKETS,
)


MT5_LAB_TARGET_CONFIDENCE = 0.70
_DYNAMIC_EXIT_MARKET_STATE_CLASSIFIER = DynamicExitMarketStateClassifier()
_DYNAMIC_EXIT_RECOMMENDATION_ENGINE = DynamicExitRecommendationEngine()
from application.replay_service import ReplayData, ReplayService
from application.research_lab_service import (
    Alpha001DashboardResearchData,
    Alpha001ParameterRankingData,
    Alpha001ResearchReportData,
    Alpha001ResearchSummaryData,
    Alpha001RobustnessData,
    BenchmarkComparisonData,
    BenchmarkData,
    ExperimentValidationData,
    LiveExperimentSignalData,
    LiveExperimentSummaryData,
    ParameterGridData,
    ResearchExperimentData,
    ResearchLabService,
    ResearchReportData,
)
from application.research_service import ResearchData, ResearchService
from application.session_service import (
    SessionService,
    SessionSnapshot,
    empty_session_snapshot,
)
from application.system_service import SystemService, SystemStatus
from core.mt5_process_probe import (
    probe_mt5_initialize,
    resolve_mt5_terminal_path,
)
from core.mt5_external_process_gate import mt5_external_process_slot, mt5_report_process_slot
from core.mt5_process_probe import terminate_process_tree
from core.operation_session import OperationSession
from domain.contracts.decision_context import DecisionContext
from domain.contracts.dynamic_exit import (
    DynamicExitMarketReading,
    DynamicExitRecommendation,
)
from domain.contracts.dynamic_exit_simulation import (
    DynamicExitSimulationDecision,
)
from domain.contracts.dynamic_exit_demo_sl import DynamicExitDemoSLExecutionResult
from domain.contracts.execution_order import ExecutionOrder
from domain.contracts.execution_result import ExecutionResult
from domain.contracts.market_snapshot import MarketSnapshot
from domain.contracts.risk_decision import RiskDecision
from domain.contracts.strategy_signal import StrategySignal
from domain.operational_model_policy import operational_model_number
from infrastructure.mt5_visual_signal_path_resolver import (
    MT5VisualSignalPathResolver,
)
from research.mt5_research_trade_plan import (
    MT5ResearchTradePlan,
    MT5ResearchTradePlanEngine,
    MT5ResearchTradePlanInput,
)
from research.traderia_certification_index import (
    TraderIACertificationEngine,
    TraderIACertificationResult,
)
from research.forex_time_layer import ForexTimeLayer
from research.post_rollover_analyzer import (
    POST_ROLLOVER_ALPHA_ID,
    POST_ROLLOVER_EVENT,
    PostRolloverAnalyzer,
    PostRolloverDecision,
)
from research.research_layer import OFFICIAL_RESEARCH_LAYERS
from market.feature_engine import FeatureSnapshot
from market.market_memory import MarketMemory
from market.regime_engine import MarketRegime, RegimeAnalysis
from market_data import (
    HistoricalDataProvider,
    HistoricalDataset,
    HistoricalDatasetCatalog,
    HistoricalDatasetMetadata,
    HistoricalDatasetQualityRepository,
    HistoricalDatasetQualityStatus,
    HistoricalDatasetQualityValidationRecord,
    MarketDataProvider,
    create_default_historical_dataset_quality_repository,
)
from paper.paper_trading_engine import PaperTradingEngine
from paper.paper_trading_engine import PaperTradingResult
from research.research_seed import build_demo_market_memory
from research.timeframe_optimizer import TimeframeOptimizationResult


_MT5_IMPORT_LOCK = threading.Lock()
_MT5_MODULE: Any | None = None


def _import_mt5_module() -> Any:
    """Importa MetaTrader5 uma vez, evitando falhas concorrentes no Streamlit."""
    global _MT5_MODULE
    with _MT5_IMPORT_LOCK:
        sys.modules.setdefault("sys", sys)
        sys.modules.setdefault("warnings", warnings)
        if _MT5_MODULE is None:
            _MT5_MODULE = importlib.import_module("MetaTrader5")
        return _MT5_MODULE


def _probe_mt5_before_inline_initialize() -> tuple[bool, str]:
    timeout_seconds = float(os.getenv("TRADERIA_MT5_PROBE_TIMEOUT_SECONDS", "3"))
    result = probe_mt5_initialize(
        timeout_seconds,
        terminal_path=resolve_mt5_terminal_path(),
    )
    return result.ok, result.message


def _mt5_inline_session_ready(mt5: Any) -> bool:
    """Reutiliza a sessao ativa sem repetir initialize() a cada leitura."""
    terminal_info = getattr(mt5, "terminal_info", None)
    account_info = getattr(mt5, "account_info", None)
    if not callable(terminal_info) or not callable(account_info):
        return False
    try:
        terminal = terminal_info()
        account = account_info()
    except (OSError, RuntimeError, ValueError, TypeError):
        return False
    if terminal is None or account is None:
        return False
    return getattr(terminal, "connected", None) is True


def _ensure_mt5_inline_session(mt5: Any) -> tuple[bool, str]:
    """Confirma sessao MT5 com sonda limitada somente quando necessario."""
    if _mt5_inline_session_ready(mt5):
        return True, "Sessao MT5 ativa reutilizada."
    probe_ok, probe_message = _probe_mt5_before_inline_initialize()
    if not probe_ok:
        return False, probe_message
    initialize = getattr(mt5, "initialize", None)
    if not callable(initialize):
        return False, "MetaTrader5.initialize indisponivel."
    terminal_path = resolve_mt5_terminal_path()
    arguments = {"path": terminal_path} if terminal_path else {}
    if not bool(initialize(**arguments)):
        error = getattr(mt5, "last_error", lambda: ("N/D", "N/D"))()
        return False, f"MT5 initialize() falhou: {error}"
    return True, "MT5 inicializado."


@dataclass(frozen=True)
class ActiveDatasetDashboardData:
    """DTO de observabilidade do dataset historico ativo."""

    asset: str
    timeframe: str
    source: str
    provider: str
    dataset_id: str
    status: str
    period: str
    candles: int | None
    last_update: str
    checksum: str
    metadata_version: str
    dataset_certification: str
    replay_status: str
    research_status: str
    architecture_status: str
    selected: bool = False


@dataclass(frozen=True)
class DatasetProfilePoint:
    """Ponto pronto para graficos do perfil do dataset."""

    label: str
    value: float


@dataclass(frozen=True)
class DatasetProfileData:
    """Perfil quantitativo pronto para exibicao no dashboard."""

    asset: str
    timeframe: str
    period: str
    candles: int
    initial_price: float
    final_price: float
    accumulated_return: float
    annualized_return: float
    annualized_volatility: float
    max_drawdown: float
    best_day: str
    best_day_return: float
    worst_day: str
    worst_day_return: float
    positive_days: int
    negative_days: int
    average_volume: float
    max_volume: int
    quality_status: str
    price_curve: list[DatasetProfilePoint] = field(default_factory=list)
    accumulated_return_curve: list[DatasetProfilePoint] = field(
        default_factory=list
    )
    daily_return_histogram: list[DatasetProfilePoint] = field(
        default_factory=list
    )
    volume_curve: list[DatasetProfilePoint] = field(default_factory=list)


@dataclass(frozen=True)
class MT5ScenarioHistoricalEvidence:
    """Evidencia historica propria de um cenario pesquisado."""

    sample_size: int = 0
    win_rate: float = 0.0
    avg_return: float = 0.0
    profit_factor: float = 0.0
    max_drawdown: float = 0.0
    source: str = "SCENARIO_HISTORICAL_EVIDENCE"
    discrimination_summary: str = "N/D"
    discrimination_metrics: dict[str, dict[str, float]] = field(default_factory=dict)


@dataclass(frozen=True)
class LiveResearchDashboardData:
    """Estado live read-only pronto para exibicao no dashboard."""

    symbol: str = "N/D"
    timeframe: str = "N/D"
    candles_ingested: int = 0
    strategies_evaluated: int = 0
    strategy_signals: int = 0
    decision_contexts: int = 0
    last_decision: str = "N/D"
    last_confidence: float = 0.0
    safety_status: str = "READ ONLY"
    has_data: bool = False
    history: list["LiveResearchHistoryRow"] = field(default_factory=list)
    session_summary: "LiveResearchSessionSummaryData" = field(
        default_factory=lambda: LiveResearchSessionSummaryData()
    )
    signal_quality: list["LiveResearchSignalQualityRow"] = field(
        default_factory=list
    )


@dataclass(frozen=True)
class LiveResearchHistoryRow:
    """Linha de historico live read-only pronta para exibicao."""

    timestamp: str
    symbol: str
    timeframe: str
    decision: str
    confidence: float
    strategy_signals: int
    decision_contexts: int


@dataclass(frozen=True)
class LiveResearchSessionSummaryData:
    """Resumo estatistico live read-only pronto para exibicao."""

    total_snapshots: int = 0
    buy_count: int = 0
    sell_count: int = 0
    wait_count: int = 0
    average_confidence: float = 0.0
    highest_confidence: float = 0.0
    lowest_confidence: float = 0.0
    last_decision: str = "N/D"
    last_timestamp: str = "N/D"


@dataclass(frozen=True)
class LiveResearchSignalQualityRow:
    """Linha de qualidade de sinal live por estrategia."""

    strategy_name: str
    signal_count: int
    buy_count: int
    sell_count: int
    wait_count: int
    average_confidence: float
    last_decision: str


@dataclass(frozen=True)
class DashboardData:
    """Dados prontos para renderizacao no dashboard."""

    system_status: SystemStatus
    market_snapshot: MarketSnapshot | None
    strategy_signal: StrategySignal | None
    session_snapshot: SessionSnapshot = empty_session_snapshot()
    configuration_data: ConfigurationData | None = None
    regime_data: RegimeData | None = None
    research_data: ResearchData | None = None
    replay_data: ReplayData | None = None
    research_lab_experiments: list[ResearchExperimentData] = field(
        default_factory=list
    )
    last_research_experiment: ResearchExperimentData | None = None
    research_benchmarks: list[BenchmarkData] = field(default_factory=list)
    benchmark_comparison: BenchmarkComparisonData | None = None
    parameter_grid_results: list[ParameterGridData] = field(
        default_factory=list
    )
    best_parameter_grid_result: ParameterGridData | None = None
    benchmark_validations: list[ExperimentValidationData] = field(
        default_factory=list
    )
    last_benchmark_validation: ExperimentValidationData | None = None
    available_research_strategies: list[str] = field(default_factory=list)
    alpha001_status: "Alpha001StatusData" = field(
        default_factory=lambda: Alpha001StatusData()
    )
    alpha001_research_report: Alpha001ResearchReportData | None = None
    alpha001_dashboard_research: Alpha001DashboardResearchData = field(
        default_factory=Alpha001DashboardResearchData
    )
    alpha001_parameter_ranking: list[Alpha001ParameterRankingData] = field(
        default_factory=list
    )
    alpha001_research_summary: Alpha001ResearchSummaryData | None = None
    alpha001_robustness: Alpha001RobustnessData | None = None
    research_report: ResearchReportData | None = None
    live_experiment_signals: list[LiveExperimentSignalData] = field(
        default_factory=list
    )
    live_experiment_summary: LiveExperimentSummaryData = field(
        default_factory=LiveExperimentSummaryData
    )
    alpha001_paper_status: "Alpha001PaperStatusData" = field(
        default_factory=lambda: Alpha001PaperStatusData()
    )
    alpha001_paper_report: "Alpha001PaperReportData" = field(
        default_factory=lambda: Alpha001PaperReportData()
    )
    active_dataset: ActiveDatasetDashboardData | None = None
    available_datasets: list[ActiveDatasetDashboardData] = field(
        default_factory=list
    )
    dataset_profile: DatasetProfileData | None = None
    live_research_data: LiveResearchDashboardData = field(
        default_factory=LiveResearchDashboardData
    )
    mt5_market_data: MT5DashboardMarketData = field(
        default_factory=MT5DashboardMarketData
    )
    mt5_forex_signals: MT5ForexSignalDashboard = field(
        default_factory=MT5ForexSignalDashboard
    )
    timeframe_optimizer: list[TimeframeOptimizationResult] = field(
        default_factory=list
    )


@dataclass(frozen=True)
class Alpha001StatusData:
    """Status operacional e arquitetural da Alpha 001."""

    strategy_name: str = "Alpha 001 - IORB"
    status: str = "pesquisa/simulaÃ§Ã£o"
    real_trading_authorized: bool = False
    broker_mt5_integrated: bool = False
    ai_authorized: bool = False
    research_lab_integrated: bool = True
    benchmark_integrated: bool = True
    statistical_validation_status: str = (
        "validaÃ§Ã£o estatÃ­stica ainda depende do Research Lab"
    )


@dataclass(frozen=True)
class Alpha001PaperPositionData:
    """DTO de posicao paper atual da Alpha001."""

    side: str
    quantity: int
    entry_price: float
    stop: float
    target: float
    status: str
    exit_price: float | None
    result_points: float
    close_reason: str | None


@dataclass(frozen=True)
class Alpha001PaperTradeData:
    """DTO de trade paper fechado da Alpha001."""

    side: str
    quantity: int
    entry_price: float
    exit_price: float
    result_points: float
    close_reason: str


@dataclass(frozen=True)
class Alpha001PaperStatusData:
    """Estado paper da Alpha001 pronto para o dashboard."""

    status: str = "PAPER ONLY"
    position: Alpha001PaperPositionData | None = None
    trades_history: list[Alpha001PaperTradeData] = field(default_factory=list)
    equity_curve: list[float] = field(default_factory=lambda: [0.0])
    accumulated_result_points: float = 0.0
    total_trades: int = 0
    real_trading_authorized: bool = False
    broker_integrated: bool = False
    mt5_integrated: bool = False


@dataclass(frozen=True)
class Alpha001PaperReportData:
    """Relatorio operacional paper Alpha001 para dashboard."""

    status: str = "PAPER ONLY"
    total_operations: int = 0
    paper_win_rate: float = 0.0
    accumulated_result_points: float = 0.0
    max_drawdown_points: float = 0.0
    max_loss_sequence: int = 0
    current_position: Alpha001PaperPositionData | None = None


@dataclass(frozen=True)
class HistoricalDatasetQualityReport:
    """Relatorio de qualidade de dataset historico."""

    dataset_id: str
    total_candles: int
    start_datetime: str | None
    end_datetime: str | None
    invalid_ohlc_candles: int = 0
    invalid_volume_candles: int = 0
    temporal_gaps: int = 0
    duplicate_timestamps: int = 0


@dataclass(frozen=True)
class HistoricalDatasetHealthSummary:
    """Resumo consolidado de saude dos datasets historicos."""

    total_datasets: int
    total_validated: int
    total_approved: int
    total_rejected: int
    total_unvalidated: int
    last_validation_at: str | None = None


@dataclass(frozen=True)
class HistoricalDatasetReadiness:
    """Classificacao de prontidao de um dataset historico."""

    dataset_id: str
    readiness: str
    reasons: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class DataReadinessGateMetrics:
    """Metricas agregadas da auditoria do Data Readiness Gate."""

    total_evaluations: int = 0
    total_allowed: int = 0
    total_blocked: int = 0
    total_replay_evaluations: int = 0
    total_research_evaluations: int = 0
    last_blocked_dataset_id: str | None = None
    last_block_reason: str | None = None
    last_evaluation_at: str | None = None


@dataclass(frozen=True)
class HistoricalProviderMetrics:
    """Metricas agregadas de datasets historicos por provider."""

    provider: str
    total_datasets: int = 0
    total_validated: int = 0
    total_approved: int = 0
    total_rejected: int = 0
    total_unvalidated: int = 0
    total_gate_evaluations: int = 0
    total_allowed: int = 0
    total_blocked: int = 0
    last_validation_at: str | None = None
    last_gate_evaluation_at: str | None = None


class DashboardServiceError(RuntimeError):
    """Falha de infraestrutura traduzida pela fachada do dashboard."""


@dataclass(frozen=True)
class DashboardService:
    """Fachada unica consumida pelo dashboard visual."""

    def get_learning_dashboard(self, page: int = 0, source: str = "", executor: str = "") -> dict:
        from application.learning_observer import observer
        from application.learning_policy import journal_page
        from application.learning_summary import learning_summary
        from application.learning_candidate_chart import candidate_comparison
        from application.learning_channel_hypothesis import manual_comparison
        from application.model30_independent import page as independent_page
        from application.model30_learning import pair_page, enabled, comparison
        collector = observer()
        return {**collector.store.page(page=page, source=source, executor=executor), "health": collector.health(),
                "journal": journal_page(collector.store), "summary": learning_summary(collector.store), "pairs": pair_page(collector.store),
                "m30_enabled": enabled(collector.store), "independent": independent_page(collector.store), "comparison": comparison(collector.store),
                "comparison_groups": comparison(collector.store, grouped=True),
                "manual_candidates": manual_comparison(collector.store),
                "candidate_comparison": candidate_comparison(collector.store)}

    def get_model_ui_state(self, selections=()):
        from application.model_ui_state import model_ui_state
        return model_ui_state(selections)

    def set_model30_enabled(self, value: bool) -> None:
        from application.model30_configuration import set_enabled
        set_enabled(value)


    market_service: MarketService = MarketService()
    system_service: SystemService = SystemService()
    configuration_service: ConfigurationService = ConfigurationService()
    regime_service: RegimeService = RegimeService()
    research_service: ResearchService = ResearchService()
    research_lab_service: ResearchLabService = field(
        default_factory=ResearchLabService
    )
    live_research_service: LiveResearchService = field(
        default_factory=LiveResearchService
    )
    mt5_market_data_service: MT5MarketDataService = field(
        default_factory=MT5MarketDataService
    )
    multi_ea_trading_lab_use_case: MultiEATradingLabUseCase = field(
        default_factory=MultiEATradingLabUseCase
    )
    lab_operational_model_service: LabOperationalModelService = field(
        default_factory=LabOperationalModelService
    )
    forex_mt5_service: ForexMT5Service = field(default_factory=ForexMT5Service)
    dynamic_exit_simulation_service: DynamicExitSimulationService = field(
        default_factory=DynamicExitSimulationService
    )
    dynamic_exit_demo_sl_execution_service: DynamicExitDemoSLExecutionService = field(
        default_factory=DynamicExitDemoSLExecutionService
    )
    replay_service: ReplayService = field(default_factory=ReplayService)
    historical_dataset_catalog: HistoricalDatasetCatalog = field(
        default_factory=HistoricalDatasetCatalog
    )
    historical_data_provider: MarketDataProvider = field(
        default_factory=HistoricalDataProvider
    )
    historical_dataset_quality_repository: HistoricalDatasetQualityRepository = field(
        default_factory=create_default_historical_dataset_quality_repository
    )
    data_readiness_gate_logger: DataReadinessGateLogger = field(
        default_factory=InMemoryDataReadinessGateLogger
    )
    paper_trading_engine: PaperTradingEngine = field(
        default_factory=PaperTradingEngine
    )
    paper_trading_service: PaperTradingService = field(
        default_factory=PaperTradingService
    )
    demo_execution_service: DemoExecutionService = field(
        default_factory=DemoExecutionService
    )
    demo_robot_execution_service: DemoExecutionService = field(
        default_factory=DemoExecutionService
    )
    mt5_demo_robot_service: MT5DemoRobotService = field(
        default_factory=MT5DemoRobotService
    )
    model28_shadow_runtime: Model28ShadowRuntime = field(
        default_factory=Model28ShadowRuntime,
        repr=False,
        compare=False,
    )
    mt5_research_trade_plan_engine: MT5ResearchTradePlanEngine = field(
        default_factory=MT5ResearchTradePlanEngine
    )
    traderia_certification_engine: TraderIACertificationEngine = field(
        default_factory=TraderIACertificationEngine
    )
    forex_time_layer: ForexTimeLayer = field(default_factory=ForexTimeLayer)
    post_rollover_analyzer: PostRolloverAnalyzer = field(
        default_factory=PostRolloverAnalyzer
    )
    mt5_visual_signal_exporter: MT5VisualSignalExporter = field(
        default_factory=MT5VisualSignalExporter
    )
    mt5_visual_signal_path_resolver: MT5VisualSignalPathResolver = field(
        default_factory=MT5VisualSignalPathResolver
    )
    mt5_research_constants: DashboardMT5HeuristicResearchViewModel = field(
        default_factory=lambda: DashboardMT5HeuristicResearchViewModel(
            status="SEM_CALIBRACAO",
            timeframe="M1",
            source="MT5_RESEARCH_SNAPSHOT",
            message=(
                "Nenhuma calibracao MT5 executada. Clique em Atualizar "
                "historico de pesquisa (5000 candles) no Laboratorio de "
                "Pesquisa para atualizar o snapshot historico."
            ),
        )
    )
    mt5_research_snapshot_cache: DashboardMT5HeuristicResearchViewModel | None = None
    last_demo_robot_status: DashboardDemoRobotViewModel = field(
        default_factory=DashboardDemoRobotViewModel
    )
    mt5_trade_history_cache: dict[int, dict[str, Any]] = field(default_factory=dict)
    mt5_position_profit_peak_store: MT5PositionProfitPeakStore = field(
        default_factory=MT5PositionProfitPeakStore,
        repr=False,
        compare=False,
    )
    mt5_trade_open_ticket_cache: set[int] = field(default_factory=set)
    mt5_trade_history_cache_status: str = "SEM_CACHE"
    mt5_trade_history_cache_message: str = "Historico MT5 ainda nao carregado."
    mt5_trade_audit_report_cache: DashboardMT5TradeAuditViewModel | None = None
    mt5_trade_audit_snapshot_signature: str = ""
    mt5_demo_execution_records_cache: list[dict[str, Any]] = field(
        default_factory=list
    )
    mt5_demo_execution_records_cache_offset: int = 0
    mt5_scenario_snapshot_cache: dict[tuple[object, ...], list[object]] = field(
        default_factory=dict,
        repr=False,
        compare=False,
    )
    mt5_scenario_trigger_cache: dict[
        tuple[object, ...],
        list[tuple[int, str, object]],
    ] = field(default_factory=dict, repr=False, compare=False)
    mt5_scenario_evidence_cache: dict[
        tuple[object, ...],
        MT5ScenarioHistoricalEvidence,
    ] = field(default_factory=dict, repr=False, compare=False)
    mt5_scenario_discrimination_cache: dict[
        tuple[object, ...],
        dict[str, bool],
    ] = field(default_factory=dict, repr=False, compare=False)
    mt5_scenario_time_context_cache: dict[tuple[str, str, str, str], object] = field(
        default_factory=dict,
        repr=False,
        compare=False,
    )
    lab_operational_decision_cache: dict[tuple[str, str], object] = field(
        default_factory=dict,
        repr=False,
        compare=False,
    )
    mt5_server_timestamp_cache_value: str = "N/D"
    mt5_server_timestamp_cache_started: float = 0.0
    mt5_visual_auto_export_last_run: float = 0.0
    model15_runtime_state_signature: str = ""
    model16_runtime_state_signature: str = ""
    session_service: SessionService = SessionService(
        OperationSession("N/D", "09:00", "18:00")
    )
    feature_snapshot: FeatureSnapshot | None = None
    regime_analysis: RegimeAnalysis | None = None
    market_memory: MarketMemory | None = None
    selected_historical_dataset_id: str | None = None
    entry_filter_max_rules: int | None = ENTRY_FILTER_MAX_RULES
    mt5_operational_model: str = MT5_OPERATIONAL_MODEL_1

    def __post_init__(self) -> None:
        self.research_lab_service.live_experiment_runner = (
            self.live_research_service.live_experiment_runner
        )
        self.live_research_service.mt5_market_data_service = (
            self.mt5_market_data_service
        )
        if self._should_preload_mt5_research_snapshot():
            stored_research = self._load_mt5_research_snapshot()
            if stored_research is not None:
                object.__setattr__(self, "mt5_research_constants", stored_research)
                object.__setattr__(
                    self,
                    "mt5_research_snapshot_cache",
                    stored_research,
                )

    def _set_entry_filter_max_rules(self, max_rules: int | None) -> None:
        """Sincroniza o limite operacional do filtro NV-V sem abrir API publica."""
        if max_rules is None:
            object.__setattr__(self, "entry_filter_max_rules", None)
            return
        object.__setattr__(self, "entry_filter_max_rules", max(1, int(max_rules)))

    def _entry_filter_rule_limit(self) -> int | None:
        value = getattr(self, "entry_filter_max_rules", ENTRY_FILTER_MAX_RULES)
        if value is None:
            return None
        return max(1, int(value or ENTRY_FILTER_MAX_RULES))

    def set_mt5_operational_model(self, model: str) -> None:
        """Seleciona qual modelo pode enviar ordem demo MT5 neste ciclo."""
        if str(model or "").upper() == MT5_OPERATIONAL_MODEL_29:
            self.set_mt5_operational_models((), basket_models=(MT5_OPERATIONAL_MODEL_29,), direct_models_enabled=False)
            return
        object.__setattr__(self, "mt5_model29_enabled", False)
        normalized = str(model or MT5_OPERATIONAL_MODEL_1).upper()
        normalized = LEGACY_MT5_OPERATIONAL_MODELS.get(normalized, normalized)
        if normalized not in {
            *MT5_SELECTABLE_OPERATIONAL_MODEL_IDS,
            MT5_OPERATIONAL_MODEL_ALL,
            MT5_OPERATIONAL_MODEL_CUSTOM,
            MT5_OPERATIONAL_MODEL_WITH_23,
            MT5_OPERATIONAL_MODEL_8_TO_17,
        }:
            normalized = MT5_OPERATIONAL_MODEL_1
        object.__setattr__(self, "mt5_operational_model", normalized)
        object.__setattr__(
            self,
            "mt5_model23_enabled",
            normalized in {MT5_OPERATIONAL_MODEL_23, MT5_OPERATIONAL_MODEL_WITH_23},
        )
        object.__setattr__(
            self,
            "mt5_model24_enabled",
            False,
        )
        object.__setattr__(
            self,
            "mt5_model25_enabled",
            False,
        )
        object.__setattr__(
            self,
            "mt5_direct_models_enabled",
            normalized not in {
                MT5_OPERATIONAL_MODEL_23,
            },
        )
        if normalized == MT5_OPERATIONAL_MODEL_ALL:
            object.__setattr__(
                self,
                "mt5_selected_operational_models",
                MT5_ACTIVE_SOURCE_MODEL_IDS,
            )
        elif normalized == MT5_OPERATIONAL_MODEL_8_TO_17:
            object.__setattr__(
                self,
                "mt5_selected_operational_models",
                MT5_OPERATIONAL_MODEL_8_TO_17_IDS,
            )
        elif normalized not in {
            MT5_OPERATIONAL_MODEL_CUSTOM,
            MT5_OPERATIONAL_MODEL_23,
            MT5_OPERATIONAL_MODEL_WITH_23,
        }:
            object.__setattr__(self, "mt5_selected_operational_models", (normalized,))
        if normalized == MT5_OPERATIONAL_MODEL_23:
            object.__setattr__(self, "mt5_selected_direct_operational_models", ())
            object.__setattr__(self, "mt5_selected_basket_models", (normalized,))
            object.__setattr__(
                self, "mt5_selected_operational_models", MT5_MODEL_23_SOURCE_MODEL_IDS
            )
        elif normalized not in {
            MT5_OPERATIONAL_MODEL_CUSTOM,
            MT5_OPERATIONAL_MODEL_WITH_23,
        }:
            direct_models = tuple(
                getattr(self, "mt5_selected_operational_models", ()) or ()
            )
            object.__setattr__(
                self, "mt5_selected_direct_operational_models", direct_models
            )
            object.__setattr__(self, "mt5_selected_basket_models", ())

    def set_mt5_operational_models(
        self,
        models: tuple[str, ...] | list[str],
        *,
        basket_mode: bool = False,
        basket_models: tuple[str, ...] | list[str] = (),
        direct_models_enabled: bool = True,
    ) -> None:
        """Seleciona livremente modelos diretos e cestas para novas entradas."""
        selected: list[str] = []
        for model in models:
            normalized = LEGACY_MT5_OPERATIONAL_MODELS.get(
                str(model or "").upper(),
                str(model or "").upper(),
            )
            if (
                normalized in MT5_ACTIVE_SOURCE_MODEL_IDS
                and normalized not in selected
            ):
                selected.append(normalized)
        selected_baskets: list[str] = []
        for model in basket_models:
            normalized = str(model or "").upper()
            if normalized in {
                MT5_OPERATIONAL_MODEL_23,
                MT5_OPERATIONAL_MODEL_29,
            } and normalized not in selected_baskets:
                selected_baskets.append(normalized)
        if basket_mode and MT5_OPERATIONAL_MODEL_23 not in selected_baskets:
            selected_baskets.append(MT5_OPERATIONAL_MODEL_23)
        if not selected and not selected_baskets:
            selected = [MT5_OPERATIONAL_MODEL_1]
        direct_enabled = bool(direct_models_enabled and selected)
        direct_models = tuple(selected) if direct_enabled else ()
        evaluation_models: list[str] = list(direct_models)
        if MT5_OPERATIONAL_MODEL_23 in selected_baskets:
            # M23 has a fixed, documented source universe. Models selected
            # beside it remain independent direct routes and must not silently
            # become M23 sources (or replace the canonical source universe).
            for model in MT5_MODEL_23_SOURCE_MODEL_IDS:
                if model not in evaluation_models:
                    evaluation_models.append(model)
        object.__setattr__(self, "mt5_selected_direct_operational_models", direct_models)
        if MT5_OPERATIONAL_MODEL_29 in selected_baskets:
            for model in MT5_MODEL_29_SOURCE_MODEL_IDS:
                if model not in evaluation_models:
                    evaluation_models.append(model)
        object.__setattr__(self, "mt5_model29_enabled", MT5_OPERATIONAL_MODEL_29 in selected_baskets)
        object.__setattr__(self, "mt5_selected_basket_models", tuple(selected_baskets))
        object.__setattr__(self, "mt5_selected_operational_models", tuple(evaluation_models))
        object.__setattr__(self, "mt5_model23_enabled", MT5_OPERATIONAL_MODEL_23 in selected_baskets)
        object.__setattr__(self, "mt5_model24_enabled", False)
        object.__setattr__(self, "mt5_model25_enabled", False)
        object.__setattr__(
            self,
            "mt5_direct_models_enabled",
            direct_enabled,
        )
        if len(selected_baskets) > 1:
            mode = MT5_OPERATIONAL_MODEL_CUSTOM
        elif selected_baskets == [MT5_OPERATIONAL_MODEL_23] and direct_enabled:
            mode = MT5_OPERATIONAL_MODEL_WITH_23
        elif selected_baskets == [MT5_OPERATIONAL_MODEL_23]:
            mode = MT5_OPERATIONAL_MODEL_23
        elif selected_baskets:
            mode = MT5_OPERATIONAL_MODEL_CUSTOM
        elif tuple(selected) == MT5_ACTIVE_SOURCE_MODEL_IDS:
            mode = MT5_OPERATIONAL_MODEL_ALL
        elif len(selected) == 1:
            mode = selected[0]
        else:
            mode = MT5_OPERATIONAL_MODEL_CUSTOM
        object.__setattr__(self, "mt5_operational_model", mode)

    def get_mt5_operational_model(self) -> str:
        selected = str(
            getattr(self, "mt5_operational_model", MT5_OPERATIONAL_MODEL_1)
            or MT5_OPERATIONAL_MODEL_1
        ).upper()
        migrated = LEGACY_MT5_OPERATIONAL_MODELS.get(selected, selected)
        if migrated not in {
            *MT5_SELECTABLE_OPERATIONAL_MODEL_IDS,
            MT5_OPERATIONAL_MODEL_ALL,
            MT5_OPERATIONAL_MODEL_CUSTOM,
            MT5_OPERATIONAL_MODEL_WITH_23,
            MT5_OPERATIONAL_MODEL_8_TO_17,
        }:
            return MT5_OPERATIONAL_MODEL_1
        return migrated

    def get_multi_ea_trading_lab_report(self) -> dict[str, Any]:
        """Retorna o ultimo resultado compacto do sublab Multi EA Trading."""
        return self.multi_ea_trading_lab_use_case.get_report()

    def run_multi_ea_trading_lab(
        self,
        source_path: str | None = None,
    ) -> dict[str, Any]:
        """Executa sob demanda a amostra local, sempre em modo de pesquisa."""
        return self.multi_ea_trading_lab_use_case.run(source_path=source_path)

    def download_multi_ea_trading_gold(self) -> dict[str, Any]:
        """Baixa XAUUSD read-only em base separada e recalcula o sublab."""
        return self.multi_ea_trading_lab_use_case.download_gold(
            self.mt5_market_data_service.provider
        )

    def download_multi_ea_trading_full_m15(self) -> dict[str, Any]:
        """Baixa M15 suficiente para cobrir todas as entradas do extrato."""
        return self.multi_ea_trading_lab_use_case.download_full_m15_history(
            self.mt5_market_data_service.provider
        )

    def _mt5_operational_models_to_evaluate(self) -> tuple[str, ...]:
        configured = tuple(
            getattr(self, "mt5_selected_operational_models", ()) or ()
        )
        if configured:
            return configured
        selected = self.get_mt5_operational_model()
        if selected == MT5_OPERATIONAL_MODEL_ALL:
            return MT5_ACTIVE_SOURCE_MODEL_IDS
        if selected == MT5_OPERATIONAL_MODEL_23:
            configured = tuple(
                getattr(self, "mt5_selected_operational_models", ()) or ()
            )
            return configured or MT5_MODEL_23_SOURCE_MODEL_IDS
        if selected == MT5_OPERATIONAL_MODEL_CUSTOM:
            configured = tuple(
                getattr(self, "mt5_selected_operational_models", ()) or ()
            )
            return configured or (MT5_OPERATIONAL_MODEL_1,)
        if selected == MT5_OPERATIONAL_MODEL_WITH_23:
            configured = tuple(
                getattr(self, "mt5_selected_operational_models", ()) or ()
            )
            return configured or MT5_MODEL_23_SOURCE_MODEL_IDS
        if selected == MT5_OPERATIONAL_MODEL_8_TO_17:
            return MT5_OPERATIONAL_MODEL_8_TO_17_IDS
        return (selected,)

    def _mt5_multi_model_selection_active(self) -> bool:
        return self.get_mt5_operational_model() in {
            MT5_OPERATIONAL_MODEL_ALL,
            MT5_OPERATIONAL_MODEL_CUSTOM,
            MT5_OPERATIONAL_MODEL_WITH_23,
            MT5_OPERATIONAL_MODEL_8_TO_17,
            MT5_OPERATIONAL_MODEL_23,
        }

    def _mt5_model23_routing_enabled(self) -> bool:
        configured = getattr(self, "mt5_model23_enabled", None)
        if configured is not None:
            return bool(configured)
        return self.get_mt5_operational_model() in {
            MT5_OPERATIONAL_MODEL_23,
            MT5_OPERATIONAL_MODEL_WITH_23,
        }

    def _mt5_model24_routing_enabled(self) -> bool:
        return False

    def _mt5_model29_routing_enabled(self) -> bool:
        return bool(getattr(self, "mt5_model29_enabled", False))

    def _mt5_model25_routing_enabled(self) -> bool:
        return False

    def _mt5_direct_routing_enabled(self) -> bool:
        configured = getattr(self, "mt5_direct_models_enabled", None)
        if configured is not None:
            return bool(configured)
        return self.get_mt5_operational_model() != MT5_OPERATIONAL_MODEL_23

    def _mt5_entry_source_models_to_evaluate(self) -> tuple[str, ...]:
        """Collapse dynamic variants onto their fixed entry calculations."""
        sources: list[str] = []
        for model_id in self._mt5_operational_models_to_evaluate():
            source = dynamic_exit_source_model(model_id) or model_id
            if source not in sources:
                sources.append(source)
        return tuple(sources)

    def get_lab_operational_decision_snapshot(self) -> dict[tuple[str, str], object]:
        """Expoe somente decisoes compactas ja calculadas pelo ciclo MT5."""
        return dict(self.lab_operational_decision_cache)

    def refresh_lab_operational_decision_snapshot(
        self,
    ) -> dict[tuple[str, str], object]:
        """Atualiza o monitor com candles ja coletados, sem nova leitura MT5."""
        demo_forward_override = (
            self._mt5_model23_routing_enabled() or self._mt5_model29_routing_enabled() or self._mt5_model24_routing_enabled()
        )
        selected_models = tuple(
            model_id
            for model_id in self._mt5_entry_source_models_to_evaluate()
            if model_id != MT5_OPERATIONAL_MODEL_1
        )
        if not selected_models:
            self.lab_operational_decision_cache.clear()
            return {}
        forex = self.get_mt5_forex_signals()
        rows_by_pair = {
            str(getattr(row, "pair", "") or "").upper(): row
            for row in list(getattr(forex, "pairs", []) or [])
        }
        candles_by_market = getattr(
            self.mt5_market_data_service,
            "latest_forex_candles",
            {},
        )
        if not isinstance(candles_by_market, dict):
            candles_by_market = {}
        refreshed: dict[tuple[str, str], object] = {}
        for model_id in selected_models:
            if model_id in MT5_CUSTOM_OPERATIONAL_MODELS:
                # M15 usa diretamente o snapshot XAUUSD/M5 e nao pertence ao
                # manifesto do Lab operacional M2/M4/M5.
                continue
            if model_id in MT5_SCOPED_M1_OPERATIONAL_MODELS:
                # M3/M6/M7 reuse the M1 Lab row already calculated in this cycle.
                continue
            for pair in self.lab_operational_model_service.results(model_id):
                source_row = rows_by_pair.get(pair)
                decision = self.lab_operational_model_service.evaluate(
                    model_id=model_id,
                    pair=pair,
                    candles_by_market=candles_by_market,
                    current_price=(
                        getattr(source_row, "last_price", None)
                        if source_row is not None
                        else None
                    ),
                    server_timestamp=self._mt5_server_timestamp(pair),
                    market_row=source_row,
                    demo_forward_override=demo_forward_override,
                )
                refreshed[(str(model_id).upper(), pair)] = decision
        self.lab_operational_decision_cache.clear()
        self.lab_operational_decision_cache.update(refreshed)
        return dict(refreshed)

    def get_dashboard_data(self) -> DashboardData:
        """Retorna dados legados do dashboard para compatibilidade temporaria."""
        snapshot = self.market_service.get_latest_market_dna()
        signal = self._to_signal(snapshot)
        configuration = self.configuration_service.get_configuration_data()
        return DashboardData(
            system_status=self.system_service.get_status(),
            market_snapshot=snapshot,
            strategy_signal=signal,
            session_snapshot=self.session_service.get_session_snapshot(),
            configuration_data=configuration,
            regime_data=self._to_regime(snapshot),
            research_data=self._to_research(snapshot),
            replay_data=self.replay_service.get_replay_data(),
            active_dataset=self._get_active_dataset_dashboard_data(),
            available_datasets=self._list_dataset_dashboard_data(),
            dataset_profile=self._get_dataset_profile_data(),
            live_research_data=self.get_live_research_data(),
            mt5_market_data=self.get_mt5_market_data(),
            mt5_forex_signals=self.get_mt5_forex_signals(),
            timeframe_optimizer=self.get_timeframe_optimization_results(),
            live_experiment_signals=self.list_live_experiment_signals(),
            live_experiment_summary=self.get_live_experiment_summary(),
            **self._research_lab_dashboard_fields(),
        )

    def get_dashboard_contract_version(self) -> str:
        """Retorna a versao do contrato DashboardService-DashboardViewModel."""
        return DASHBOARD_VIEW_MODEL_CONTRACT_VERSION

    def get_dashboard_view_model(self) -> DashboardViewModel:
        """Retorna contrato unico e estavel para a UI do dashboard."""
        data = self.get_dashboard_data()
        mt5_heuristic_research = self.get_mt5_research_constants()
        return DashboardViewModel(
            contract_version=self.get_dashboard_contract_version(),
            system_status=self._to_view_model_system_status(data),
            replay_status=self._to_view_model_replay_status(data),
            live_research_status=self._to_view_model_live_status(data),
            live_session_summary=self._to_view_model_live_summary(data),
            live_signal_quality=self._to_view_model_signal_quality(data),
            live_history=self._to_view_model_live_history(data),
            research_status=self._to_view_model_research_status(data),
            safety_status=self._to_view_model_safety_status(data),
            mt5_market_data=self._to_view_model_mt5_market_data(data),
            mt5_forex_signals=self._to_view_model_mt5_forex_signals(
                data,
                mt5_heuristic_research,
            ),
            timeframe_optimizer=self._to_view_model_timeframe_optimizer(data),
            mt5_heuristic_research=mt5_heuristic_research,
            demo_robot=self.get_demo_robot_status(),
            mt5_trade_audit=self.get_mt5_trade_audit_report(),
            compatibility_data=data,
        )

    def get_light_dashboard_view_model(self) -> DashboardViewModel:
        """Retorna contrato leve para a abertura do dashboard."""
        snapshot = self.market_service.get_latest_market_dna()
        mt5_heuristic_research = self.get_mt5_research_constants()
        data = DashboardData(
            system_status=self.system_service.get_status(),
            market_snapshot=snapshot,
            strategy_signal=self._to_signal(snapshot),
            session_snapshot=self.session_service.get_session_snapshot(),
            configuration_data=self.configuration_service.get_configuration_data(),
            regime_data=self._to_regime(snapshot),
            research_data=self._to_research(snapshot),
            replay_data=self.replay_service.get_replay_data(),
            active_dataset=self._get_active_dataset_dashboard_data(),
            available_datasets=self._list_dataset_dashboard_data(),
            dataset_profile=self._get_dataset_profile_data(),
            live_research_data=self.get_live_research_data(),
            mt5_market_data=self.get_mt5_market_data(),
            mt5_forex_signals=self.mt5_market_data_service.latest_forex_signal_dashboard,
            timeframe_optimizer=self.get_timeframe_optimization_results(),
            live_experiment_signals=self.list_live_experiment_signals(),
            live_experiment_summary=self.get_live_experiment_summary(),
            **self._research_lab_dashboard_fields(),
        )
        return DashboardViewModel(
            contract_version=self.get_dashboard_contract_version(),
            system_status=self._to_view_model_system_status(data),
            replay_status=self._to_view_model_replay_status(data),
            live_research_status=self._to_view_model_live_status(data),
            live_session_summary=self._to_view_model_live_summary(data),
            live_signal_quality=self._to_view_model_signal_quality(data),
            live_history=self._to_view_model_live_history(data),
            research_status=self._to_view_model_research_status(data),
            safety_status=self._to_view_model_safety_status(data),
            mt5_market_data=self._to_view_model_mt5_market_data(data),
            mt5_forex_signals=self._to_view_model_mt5_forex_signals(
                data,
                mt5_heuristic_research,
            ),
            timeframe_optimizer=self._to_view_model_timeframe_optimizer(data),
            mt5_heuristic_research=mt5_heuristic_research,
            demo_robot=self.get_demo_robot_status(),
            compatibility_data=data,
        )

    def get_mt5_market_data(self) -> MT5DashboardMarketData:
        """Retorna estado MT5 read-only pela fachada do dashboard."""
        return self.mt5_market_data_service.get_dashboard_market_data()

    def load_mt5_market_data(
        self,
        symbol: str = "EURUSD",
        timeframe: str = "M1",
        count: int | None = None,
    ) -> MT5DashboardMarketData:
        """Carrega candles MT5 em modo somente leitura pela fachada."""
        return self.mt5_market_data_service.load_dashboard_market_data(
            symbol=symbol,
            timeframe=timeframe,
            count=count,
        )

    def get_mt5_forex_signals(self) -> MT5ForexSignalDashboard:
        """Retorna o painel Forex MT5 pela fachada do dashboard."""
        return self.mt5_market_data_service.get_forex_signal_dashboard()

    def get_mt5_forex_runtime_view_model(self) -> DashboardMT5ForexSignalViewModel:
        """Publica leitura Forex leve ja enriquecida pelas constantes do Lab."""
        return self._to_view_model_mt5_forex_signals(
            self.get_mt5_forex_signals(),
            self.get_mt5_research_constants(),
        )

    def get_fast_mt5_forex_snapshot(self) -> DashboardMT5ForexSignalViewModel | None:
        """Monta snapshot Forex leve pela fachada read-only, sem operacao MT5."""
        file_snapshot = self._get_fast_mt5_forex_snapshot_from_file()
        if file_snapshot is not None:
            return file_snapshot
        status = self.forex_mt5_service.get_status()
        if not bool(getattr(status, "connected", False)):
            return None
        signals = self.forex_mt5_service.get_signals(
            timeframe=str(getattr(status, "timeframe", "M1") or "M1")
        )
        now = datetime.now(timezone.utc).isoformat()
        rows = [
            DashboardMT5ForexSignalRowViewModel(
                pair=signal.pair,
                status="OK" if signal.price else "SEM_TICK",
                last_price=signal.price if signal.price else None,
                last_candle_time=signal.last_update or now,
                active_model="MT5_FAST_SNAPSHOT",
                decision=signal.decision,
                confidence=1.0 if signal.is_positioned else 0.0,
                reason=(
                    f"Posicao aberta no MT5: {signal.position_side}"
                    if signal.is_positioned
                    else "Leitura MT5 online; sem posicao aberta no par."
                ),
                timeframe=signal.timeframe,
                configured_candles=500,
                requested_candles=500,
                received_candles=1 if signal.price else 0,
                last_update=signal.last_update or now,
                diagnostics_status="OK" if signal.price else "SEM_TICK",
                research_plan_stop=signal.dynamic_exit_candidate_stop,
                research_plan_target=None,
                research_plan_stop_management=signal.stop_management,
                research_plan_reason="Snapshot rapido via fachada read-only.",
                dynamic_exit_policy=signal.dynamic_exit_policy,
                dynamic_exit_action=signal.dynamic_exit_action,
                dynamic_exit_reason=signal.dynamic_exit_reason,
                dynamic_exit_confidence=signal.dynamic_exit_confidence,
                dynamic_exit_market_state=signal.dynamic_exit_market_state,
                dynamic_exit_r_multiple=signal.dynamic_exit_r_multiple,
                dynamic_exit_candidate_stop=signal.dynamic_exit_candidate_stop,
                dynamic_exit_allowed_to_execute_demo=False,
                dynamic_exit_source=signal.dynamic_exit_source,
                mt5_position=signal.position_side if signal.is_positioned else "N/D",
            )
            for signal in signals
        ]
        return DashboardMT5ForexSignalViewModel(
            connection_status=status.status,
            server=status.server,
            account=status.account,
            account_type="N/D",
            timeframe=status.timeframe,
            pairs=rows,
            available_pairs=[row.pair for row in rows],
            unavailable_pairs=[row.pair for row in rows if row.status != "OK"],
            message="MT5 online por snapshot rapido da fachada read-only.",
            read_only_status="SOMENTE ANALISE DE MERCADO",
            real_operation_authorized=False,
            connection_health=status.status,
            connection_health_icon="ONLINE",
            last_update=now,
            last_mt5_read=now,
            last_candle_time=now,
            refresh_id=1,
            health_message=status.message,
            mt5_safe_mode=True,
            safe_mode_status=status.status,
            safe_mode_received_candles=sum(
                1 for row in rows if row.received_candles > 0
            ),
            safe_mode_last_price=next(
                (row.last_price for row in rows if row.last_price),
                None,
            ),
        )

    def _get_fast_mt5_forex_snapshot_from_file(
        self,
    ) -> DashboardMT5ForexSignalViewModel | None:
        path = Path(
            os.getenv(
                "TRADERIA_MT5_FAST_SNAPSHOT_PATH",
                ".traderia/fast_mt5_snapshot.json",
            )
        )
        if not path.exists():
            return None
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return None
        rows = [
            DashboardMT5ForexSignalRowViewModel(
                pair=str(row.get("pair", "N/D")),
                status=str(row.get("status", "N/D")),
                last_price=self._float_or_none(row.get("last_price")),
                last_candle_time=str(row.get("last_update", "N/D")),
                active_model=str(row.get("active_model", "MT5_FAST_SNAPSHOT")),
                decision=str(row.get("decision", "WAIT")),
                confidence=float(row.get("confidence", 0.0) or 0.0),
                reason=str(row.get("reason", "Snapshot MT5.")),
                timeframe=str(row.get("timeframe", "M1")),
                configured_candles=500,
                requested_candles=500,
                received_candles=int(row.get("received_candles", 0) or 0),
                last_update=str(row.get("last_update", "N/D")),
                diagnostics_status=str(row.get("diagnostics_status", "OK")),
                research_plan_stop=self._float_or_none(row.get("stop")),
                research_plan_target=self._float_or_none(row.get("target")),
                research_plan_stop_management=str(
                    row.get("stop_management", "ATR_TRAILING_STOP")
                ),
                research_plan_reason=str(row.get("reason", "Snapshot rapido MT5.")),
            )
            for row in list(payload.get("pairs", []) or [])
            if isinstance(row, dict)
        ]
        if not rows:
            return None
        connection_status = str(payload.get("connection_status", "ONLINE"))
        generated_at = str(payload.get("generated_at", ""))
        return DashboardMT5ForexSignalViewModel(
            connection_status=connection_status,
            server=str(payload.get("server", "N/D")),
            account=str(payload.get("account", "N/D")),
            account_type=str(payload.get("account_type", "N/D")),
            timeframe=str(payload.get("timeframe", "M1")),
            pairs=rows,
            available_pairs=[row.pair for row in rows],
            unavailable_pairs=[row.pair for row in rows if row.status != "OK"],
            message=str(payload.get("message", "MT5 online por snapshot rapido.")),
            read_only_status="SOMENTE ANALISE DE MERCADO",
            real_operation_authorized=False,
            connection_health=connection_status,
            connection_health_icon="ONLINE" if connection_status == "ONLINE" else "OFFLINE",
            last_update=generated_at,
            last_mt5_read=generated_at,
            last_candle_time=generated_at,
            refresh_id=1,
            health_message=str(payload.get("message", "MT5 conectado em modo leitura.")),
            mt5_safe_mode=True,
            safe_mode_status=connection_status,
            safe_mode_received_candles=sum(1 for row in rows if row.received_candles > 0),
            safe_mode_last_price=next((row.last_price for row in rows if row.last_price), None),
        )

    def load_mt5_forex_signals(
        self,
        timeframe: str = "M1",
    ) -> MT5ForexSignalDashboard:
        """Atualiza leitura Forex MT5 em modo leve e somente analise."""
        selected_models = self._mt5_entry_source_models_to_evaluate()
        self._seed_operational_m5_from_local_history(selected_models)
        ensure_connection = getattr(
            self.mt5_market_data_service,
            "ensure_provider_connection",
            None,
        )
        if callable(ensure_connection):
            # O aquecimento M5 ocorre antes do lote principal. No provider
            # in-process a sessao precisa estar inicializada para symbol_info
            # e copy_rates_from_pos responderem nesse primeiro passo.
            ensure_connection()
        timeframes_by_pair = self._mt5_lab_timeframes_by_pair()
        if timeframes_by_pair and hasattr(
            self.mt5_market_data_service,
            "load_forex_signal_dashboard_for_timeframes",
        ):
            data = self.mt5_market_data_service.load_forex_signal_dashboard_for_timeframes(
                timeframes_by_pair,
                fallback_timeframe=timeframe,
            )
        else:
            data = self.mt5_market_data_service.load_forex_signal_dashboard(
                timeframe=timeframe,
            )
        primary_snapshot_publisher = getattr(
            self,
            "_mt5_primary_snapshot_publisher",
            None,
        )
        if callable(primary_snapshot_publisher):
            try:
                primary_snapshot_publisher(data)
            except (OSError, RuntimeError, TypeError, ValueError):
                # A publicacao visual nunca interrompe o ciclo operacional.
                pass

        # A leitura principal acima publica primeiro o estado online. Todos os
        # candles suplementares sao reunidos em um unico lote para que modelos
        # ativos nao abram consultas MT5 repetidas no mesmo ciclo.
        supplemental_required: dict[str, set[str]] = {}

        def require_supplemental(pair: str, timeframe_label: str) -> None:
            supplemental_required.setdefault(str(pair).upper(), set()).add(
                str(timeframe_label).upper()
            )

        if MT5_OPERATIONAL_MODEL_3 in selected_models:
            require_supplemental(MODEL_8_SYMBOL, MODEL_8_TIMEFRAME)
        if {
            MT5_OPERATIONAL_MODEL_8,
            MT5_OPERATIONAL_MODEL_9,
            MT5_OPERATIONAL_MODEL_10,
            MT5_OPERATIONAL_MODEL_11,
            MT5_OPERATIONAL_MODEL_12,
            MT5_OPERATIONAL_MODEL_24,
        }.intersection(selected_models):
            require_supplemental(MODEL_8_SYMBOL, MODEL_8_TIMEFRAME)
        supplemental_refresh = getattr(
            self.mt5_market_data_service,
            "refresh_supplemental_forex_candles",
            None,
        )
        if callable(supplemental_refresh) and (
            {
                MT5_OPERATIONAL_MODEL_26,
                MT5_OPERATIONAL_MODEL_27,
            }.intersection(selected_models)
        ):
            require_supplemental(MODEL_26_SYMBOL, MODEL_26_TIMEFRAME)
        if (
            callable(supplemental_refresh)
            and MT5_OPERATIONAL_MODEL_28 in selected_models
            and self.model28_shadow_runtime.has_active_specs()
        ):
            for symbol, timeframe_label in self.model28_shadow_runtime.active_markets():
                require_supplemental(symbol, timeframe_label)
        if set(FOREX_SMA_RSI_MODEL_IDS).intersection(selected_models):
            for pair in FOREX_SMA_RSI_PAIRS:
                require_supplemental(pair, FOREX_SMA_RSI_TIMEFRAME)
        if MT5_OPERATIONAL_MODEL_25 in selected_models:
            for pair in MODEL_25_SYMBOLS:
                require_supplemental(pair, MODEL_25_TIMEFRAME)
        researched_models = tuple(
            model
            for model in selected_models
            if model != MT5_OPERATIONAL_MODEL_1
            and model not in MT5_SCOPED_M1_OPERATIONAL_MODELS
            and model not in MT5_CUSTOM_OPERATIONAL_MODELS
        )
        required = (
            self.lab_operational_model_service.required_timeframes(researched_models)
            if researched_models
            else {}
        )
        for pair, timeframe_labels in required.items():
            for timeframe_label in timeframe_labels:
                require_supplemental(pair, timeframe_label)
        if self._mt5_model23_routing_enabled() or self._mt5_model29_routing_enabled():
            # M23 context is required even without an active M28 contract.
            for market_row in list(getattr(data, "pairs", ()) or ()):
                market_symbol = str(getattr(market_row, "pair", "") or "").upper()
                if market_symbol:
                    require_supplemental(market_symbol, "M5")
        if callable(supplemental_refresh) and supplemental_required:
            supplemental_refresh(
                supplemental_required,
                full_count=OPERATIONAL_INDICATOR_RAW_CANDLES,
            )
        if {
            MT5_OPERATIONAL_MODEL_23,
            MT5_OPERATIONAL_MODEL_28,
        }.intersection(selected_models):
            self._refresh_model28_live_shadow()
        self._auto_export_mt5_visual_signals()
        return data

    def _model28_context_check(self, symbol, selection=None):
        """Guard M28 entries using the shared confirmed read and causal record."""
        from time import perf_counter
        key = (str(symbol).upper(), MODEL_28_TIMEFRAME)
        market = getattr(self, "mt5_market_data_service", None)
        runtime = getattr(self, "model28_shadow_runtime", None)
        latest = getattr(runtime, "latest_record", None)
        record = latest(*key) if callable(latest) else None
        result = validate_model28_context(
            rows=getattr(market, "latest_forex_candles", {}).get(key, ()),
            record=record,
            observed_at=getattr(market, "m23_context_observed_at", {}).get(key),
            now=perf_counter(),
            seed_only=key in getattr(market, "supplemental_forex_seed_only_keys", set()),
            selection=selection,
        )
        self._record_m28_context_diagnostic(key[0], {
            **result.audit(),
            "m28_context_sync_version": "2026-09-11",
            "m28_realized_context_filter_enabled": bool(getattr(runtime, "_realized_filter_enabled", False)),
        })
        return result

    def _model28_entry_context_check(self, symbol, plan):
        """Recheck a queued plan immediately before handing it to execution."""
        selection = self.get_model28_live_selection(symbol)
        result = self._model28_context_check(symbol, selection)
        if not result.ready:
            return result
        parameters = dict(plan.stop_management_parameters or {})
        if (
            selection is None
            or parameters.get("pattern_occurrence_id") != selection.occurrence_id
            or parameters.get("m28_context_candle") != result.audit().get("m28_context_candle")
        ):
            result = replace(result, ready=False, status="PLAN_CONTEXT_CHANGED",
                             reason="O contexto ou padrao mudou; aguarde a remontagem do plano M28.")
            self._record_m28_context_diagnostic(symbol, result.audit())
        return result

    def _record_m28_context_diagnostic(self, symbol, audit):
        """Keep a small local record of the input gate without account data."""
        try:
            path = Path(".traderia/runtime/m28_context_sync_latest.json")
            try:
                payload = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                payload = {}
            markets = payload.get("markets", {}) if isinstance(payload, dict) else {}
            if not isinstance(markets, dict):
                markets = {}
            markets[str(symbol).upper()] = dict(audit)
            payload = {
                "updated_at": datetime.now(timezone.utc).isoformat(),
                "markets": dict(list(markets.items())[-64:]),
            }
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        except (OSError, TypeError, ValueError):
            # Diagnostics must never change a failed gate into an allowed entry.
            pass

    def get_model28_live_selection(
        self,
        symbol: str | None = None,
    ) -> Model28LiveSelection | None:
        """Expose a pattern only while its M5 context has a confirmed live read."""
        if symbol is None:
            selections = self.list_model28_live_selections()
            return max(selections, key=lambda item: item.selected_at) if selections else None
        if not self._model28_context_check(symbol).ready:
            return None
        selection = self.model28_shadow_runtime.live_selection(symbol)
        if selection is not None and not self._model28_context_check(symbol, selection).ready:
            return None
        return selection

    def list_model28_live_selections(self) -> tuple[Model28LiveSelection, ...]:
        """Use the same live-data gate in the report and in the order plan."""
        selections = (
            self.get_model28_live_selection(symbol)
            for symbol, timeframe in self.model28_shadow_runtime.active_markets()
            if timeframe == MODEL_28_TIMEFRAME
        )
        return tuple(sorted(
            (item for item in selections if item is not None),
            key=lambda item: (item.symbol, item.timeframe),
        ))

    def has_model28_operational_contracts(self) -> bool:
        """Report whether any 100k-ranked M28 Demo contract can create entries."""

        return self.model28_shadow_runtime.has_active_specs()

    def _refresh_model28_live_shadow(self) -> Model28LiveSelection | None:
        """Feed every promoted M28 market from the shared M5 cache."""

        if not self.model28_shadow_runtime.has_active_specs():
            return None
        candles_by_market = getattr(
            self.mt5_market_data_service,
            "latest_forex_candles",
            {},
        )
        if not isinstance(candles_by_market, dict):
            return None
        latest: Model28LiveSelection | None = None
        for symbol, timeframe in self.model28_shadow_runtime.active_markets():
            rows = list(candles_by_market.get((symbol, timeframe), []) or [])
            if len(rows) < 2:
                continue
            try:
                selected = self.model28_shadow_runtime.synchronize_mt5_closed_candles(
                    rows[:-1],
                    symbol=symbol,
                    timeframe=timeframe,
                )
                if selected is not None:
                    latest = selected
            except (OSError, TypeError, ValueError, RuntimeError):
                # Pesquisa adaptativa nunca interrompe o ciclo operacional.
                continue
        return latest or self.model28_shadow_runtime.live_selection()

    def _seed_operational_m5_from_local_history(
        self,
        selected_models: tuple[str, ...],
    ) -> None:
        """Preaquece M3 e M8-M17 com 200 fechadas mais a atual, sem dado stale."""
        requested: set[str] = set()
        if {
            MT5_OPERATIONAL_MODEL_3,
            MT5_OPERATIONAL_MODEL_8,
            MT5_OPERATIONAL_MODEL_9,
            MT5_OPERATIONAL_MODEL_10,
            MT5_OPERATIONAL_MODEL_11,
            MT5_OPERATIONAL_MODEL_12,
            MT5_OPERATIONAL_MODEL_24,
        }.intersection(selected_models):
            requested.add(MODEL_8_SYMBOL)
        if set(FOREX_SMA_RSI_MODEL_IDS).intersection(selected_models):
            requested.update(FOREX_SMA_RSI_PAIRS)
        if MT5_OPERATIONAL_MODEL_25 in selected_models:
            requested.update(MODEL_25_SYMBOLS)
        candles_by_market = getattr(
            self.mt5_market_data_service,
            "latest_forex_candles",
            {},
        )
        missing = {
            pair
            for pair in requested
            if len(list(candles_by_market.get((pair, "M5"), []) or []))
            < OPERATIONAL_INDICATOR_RAW_CANDLES
        }
        if not missing:
            return
        database_path = self.mt5_research_history_database_path()
        if not database_path.exists():
            return
        seeded: dict[tuple[str, str], list[Candle]] = {}
        try:
            uri = f"file:{database_path.resolve().as_posix()}?mode=ro"
            with sqlite3.connect(uri, uri=True, timeout=3.0) as connection:
                for pair in sorted(missing):
                    records = connection.execute(
                        """
                        SELECT candle_time, open, high, low, close, volume
                        FROM mt5_history_candles
                        WHERE pair = ? AND timeframe = 'M5'
                        ORDER BY candle_time DESC
                        LIMIT ?
                        """,
                        (pair, OPERATIONAL_INDICATOR_RAW_CANDLES),
                    ).fetchall()
                    if len(records) != OPERATIONAL_INDICATOR_RAW_CANDLES:
                        continue
                    seeded[(pair, "M5")] = [
                        Candle(
                            data=str(candle_time),
                            abertura=float(open_price),
                            maxima=float(high),
                            minima=float(low),
                            fechamento=float(close),
                            volume=int(volume or 0),
                        )
                        for (
                            candle_time,
                            open_price,
                            high,
                            low,
                            close,
                            volume,
                        ) in reversed(records)
                    ]
        except sqlite3.Error:
            return
        seed = getattr(
            self.mt5_market_data_service,
            "seed_supplemental_forex_candles",
            None,
        )
        if callable(seed):
            seed(seeded)

    def _mt5_lab_timeframes_by_pair(self) -> dict[str, str]:
        selected = self.get_mt5_operational_model()
        selected = dynamic_exit_source_model(selected) or selected
        if selected == MT5_OPERATIONAL_MODEL_25:
            return {pair: MODEL_25_TIMEFRAME for pair in MODEL_25_SYMBOLS}
        if selected in FOREX_SMA_RSI_MODEL_IDS:
            return {pair: FOREX_SMA_RSI_TIMEFRAME for pair in FOREX_SMA_RSI_PAIRS}
        if selected in {MT5_OPERATIONAL_MODEL_26, MT5_OPERATIONAL_MODEL_27}:
            return {MODEL_26_SYMBOL: MODEL_26_TIMEFRAME}
        if selected in {
            MT5_OPERATIONAL_MODEL_3,
            MT5_OPERATIONAL_MODEL_8,
            MT5_OPERATIONAL_MODEL_9,
            MT5_OPERATIONAL_MODEL_10,
            MT5_OPERATIONAL_MODEL_11,
            MT5_OPERATIONAL_MODEL_12,
        }:
            return {MODEL_8_SYMBOL: MODEL_8_TIMEFRAME}
        if selected in MT5_LAB_OPERATIONAL_MODELS:
            return self.lab_operational_model_service.timeframes_by_pair(selected)
        research = self.get_mt5_research_constants()
        timeframes: dict[str, str] = {}
        allowed_pairs: set[str] | None = None
        if selected == MT5_OPERATIONAL_MODEL_6:
            allowed_pairs = set(MODEL_6_FOREX_EXPANSION_PAIRS)
        elif selected == MT5_OPERATIONAL_MODEL_7:
            allowed_pairs = set(MODEL_7_ALTERNATIVE_MARKETS)
        for row in list(getattr(research, "rows", []) or []):
            pair = str(getattr(row, "pair", "") or "").upper()
            if allowed_pairs is not None and pair not in allowed_pairs:
                continue
            timeframe = self._research_row_winner_timeframe(row)
            if pair and timeframe:
                timeframes[pair] = timeframe
        return timeframes

    def get_mt5_research_constants(self) -> DashboardMT5HeuristicResearchViewModel:
        """Retorna a ultima calibracao MT5 aprovada pelo Research Lab."""
        if list(getattr(self.mt5_research_constants, "rows", []) or []):
            return self.mt5_research_constants
        current_status = str(getattr(self.mt5_research_constants, "status", ""))
        if current_status not in {"SEM_DADOS", "SEM_CALIBRACAO"}:
            return self.mt5_research_constants
        stored_research = self._mt5_research_rows_snapshot()
        if stored_research is not None:
            return stored_research
        return self.mt5_research_constants

    def get_mt5_research_report_snapshot(self) -> DashboardMT5HeuristicResearchViewModel:
        """Retorna o snapshot completo quando a aba Lab precisa de relatorios."""
        return self._mt5_research_source_for_reports()

    def get_research_layer_definitions(self) -> list[dict[str, object]]:
        """Retorna a ordem oficial das camadas de conhecimento do Research Lab."""
        return [
            {
                "index": definition.index,
                "layer": definition.layer.value,
                "title": definition.title,
                "question": definition.question,
                "responsibility": definition.responsibility,
            }
            for definition in OFFICIAL_RESEARCH_LAYERS
        ]

    def suggest_mt5_lab_setups(
        self,
        target_confidence: float = MT5_LAB_TARGET_CONFIDENCE,
    ) -> list[DashboardMT5SetupSuggestionViewModel]:
        """Sugere setups a partir do snapshot persistido do Research Lab."""
        research = self._mt5_research_source_for_reports()
        if list(getattr(research, "rows", []) or []):
            return self._mt5_setup_suggestions_from_rows(research, target_confidence)
        scenarios = list(getattr(research, "scenario_ranking", []) or [])
        if not scenarios:
            return self._mt5_setup_suggestions_from_rows(research, target_confidence)
        pairs = sorted(
            {
                str(getattr(scenario, "pair", "") or "").upper()
                for scenario in scenarios
                if str(getattr(scenario, "pair", "") or "").strip()
            }
        )
        suggestions: list[DashboardMT5SetupSuggestionViewModel] = []
        for pair in pairs:
            pair_scenarios = [
                scenario
                for scenario in scenarios
                if str(getattr(scenario, "pair", "") or "").upper() == pair
            ]
            selected = self._select_mt5_setup_suggestion(
                pair_scenarios,
                target_confidence,
            )
            if selected is not None:
                selected_parameters = dict(getattr(selected, "parameters", {}) or {})
                beta_id, beta_version, beta_mode, beta_reason = (
                    self._mt5_beta_descriptor_from_parameters(
                        selected_parameters,
                        beta_id=str(getattr(selected, "beta_id", "BETA001") or "BETA001"),
                        beta_version=str(
                            getattr(selected, "beta_version", "BETA v1") or "BETA v1"
                        ),
                        beta_mode=str(
                            getattr(selected, "beta_mode", "PROTECT_ONLY")
                            or "PROTECT_ONLY"
                        ),
                        beta_reason=str(
                            getattr(
                                selected,
                                "beta_reason",
                                "Position Manager administra a saida apos a entrada.",
                            )
                            or "Position Manager administra a saida apos a entrada."
                        ),
                    )
                )
                suggestions.append(
                    DashboardMT5SetupSuggestionViewModel(
                        alpha_id=str(getattr(selected, "alpha_id", "ALPHA001")),
                        pair=str(getattr(selected, "pair", pair)),
                        timeframe=str(getattr(selected, "timeframe", "M1")),
                        model=str(getattr(selected, "model", "WAIT_NO_EDGE")),
                        decision=str(getattr(selected, "decision", "WAIT")),
                        parameters=selected_parameters,
                        beta_id=beta_id,
                        beta_version=beta_version,
                        beta_mode=beta_mode,
                        beta_reason=beta_reason,
                        exit_model=str(
                            getattr(
                                selected,
                                "exit_model",
                                (getattr(selected, "parameters", {}) or {}).get(
                                    "exit_model",
                                    "INITIAL_RISK_PLAN",
                                ),
                            )
                            or "INITIAL_RISK_PLAN"
                        ),
                        stop_management=str(
                            (getattr(selected, "parameters", {}) or {}).get(
                                "stop_management",
                                getattr(selected, "stop_management", "FIXED_STOP"),
                            )
                            or "FIXED_STOP"
                        ),
                        stop_management_reason=(
                            "Hint legado preservado; saida real decidida pelo Position Manager."
                        ),
                        score=float(getattr(selected, "score", 0.0) or 0.0),
                        lab_confidence=float(
                            getattr(selected, "lab_confidence", 0.0) or 0.0
                        ),
                        lab_confidence_sample_size=int(
                            getattr(selected, "lab_confidence_sample_size", 0) or 0
                        ),
                        lab_confidence_profit_factor=float(
                            getattr(selected, "lab_confidence_profit_factor", 0.0)
                            or 0.0
                        ),
                        lab_confidence_expectancy=float(
                            getattr(selected, "lab_confidence_expectancy", 0.0)
                            or 0.0
                        ),
                        lab_confidence_max_drawdown=float(
                            getattr(selected, "lab_confidence_max_drawdown", 0.0)
                            or 0.0
                        ),
                        lab_confidence_source=str(
                            getattr(selected, "lab_confidence_source", "N/D")
                            or "N/D"
                        ),
                        target_confidence=float(target_confidence),
                        status=self._mt5_setup_suggestion_status(
                            selected,
                            target_confidence,
                        ),
                        reason=str(getattr(selected, "reason", "N/D")),
                        source=str(getattr(research, "source", "MT5_RESEARCH_SNAPSHOT")),
                    )
                )
        return suggestions

    def _mt5_setup_suggestions_from_rows(
        self,
        research: DashboardMT5HeuristicResearchViewModel,
        target_confidence: float,
    ) -> list[DashboardMT5SetupSuggestionViewModel]:
        """Monta sugestoes pelo resumo leve rows quando o ranking completo e grande."""
        suggestions: list[DashboardMT5SetupSuggestionViewModel] = []
        for row in list(getattr(research, "rows", []) or []):
            pair = str(getattr(row, "pair", "") or "").upper()
            if not pair:
                continue
            configuration = dict(getattr(row, "final_configuration", {}) or {})
            if self._mt5_research_only_parameters(configuration):
                continue
            timeframe = str(
                configuration.get(
                    "timeframe",
                    getattr(row, "ideal_timeframe", getattr(row, "timeframe", "M1")),
                )
                or "M1"
            )
            beta_id, beta_version, beta_mode, beta_reason = (
                self._mt5_beta_descriptor_from_parameters(
                    configuration,
                    beta_id=str(
                        configuration.get(
                            "beta_id",
                            getattr(row, "beta_id", "BETA001"),
                        )
                        or "BETA001"
                    ),
                    beta_version=str(
                        configuration.get(
                            "beta_version",
                            getattr(row, "beta_version", "BETA v1"),
                        )
                        or "BETA v1"
                    ),
                    beta_mode=str(
                        configuration.get(
                            "beta_mode",
                            getattr(row, "beta_mode", "PROTECT_ONLY"),
                        )
                        or "PROTECT_ONLY"
                    ),
                    beta_reason=str(
                        configuration.get(
                            "beta_reason",
                            getattr(
                                row,
                                "beta_reason",
                                "Position Manager administra a saida apos a entrada.",
                            ),
                        )
                        or "Position Manager administra a saida apos a entrada."
                    ),
                )
            )
            suggestions.append(
                DashboardMT5SetupSuggestionViewModel(
                    alpha_id=str(configuration.get("alpha", "ALPHA001")),
                    pair=pair,
                    timeframe=timeframe,
                    model=str(
                        configuration.get(
                            "modelo",
                            getattr(row, "recommended_heuristic", "WAIT_NO_EDGE"),
                        )
                    ),
                    decision=str(getattr(row, "decision", "WAIT")),
                    parameters=configuration,
                    beta_id=beta_id,
                    beta_version=beta_version,
                    beta_mode=beta_mode,
                    beta_reason=beta_reason,
                    exit_model=str(
                        configuration.get(
                            "exit_model",
                            "INITIAL_RISK_PLAN",
                        )
                    ),
                    stop_management=str(
                        configuration.get("stop_management", "FIXED_STOP")
                    ),
                    stop_management_reason=(
                        "Hint legado preservado; saida real decidida pelo Position Manager."
                    ),
                    score=float(getattr(row, "score", 0.0) or 0.0),
                    lab_confidence=float(getattr(row, "confidence", 0.0) or 0.0),
                    lab_confidence_sample_size=int(
                        getattr(row, "sample_size", 0) or 0
                    ),
                    lab_confidence_profit_factor=float(
                        getattr(row, "profit_factor", 0.0) or 0.0
                    ),
                    lab_confidence_expectancy=float(
                        getattr(row, "avg_return", 0.0) or 0.0
                    ),
                    lab_confidence_max_drawdown=float(
                        getattr(row, "max_drawdown", 0.0) or 0.0
                    ),
                    lab_confidence_source=str(
                        getattr(row, "research_cache_status", "ROW_SUMMARY")
                        or "ROW_SUMMARY"
                    ),
                    target_confidence=float(target_confidence),
                    status=(
                        "SUGERIDO_70"
                        if float(getattr(row, "confidence", 0.0) or 0.0)
                        >= target_confidence
                        else "MAIS_PROXIMO_DE_70"
                    ),
                    reason=str(getattr(row, "reason", "N/D")),
                    source=str(getattr(research, "source", "MT5_RESEARCH_SNAPSHOT")),
                )
            )
        return sorted(
            suggestions,
            key=lambda item: (
                str(getattr(item, "pair", "")),
                -float(getattr(item, "lab_confidence", 0.0) or 0.0),
            ),
        )

    def get_mt5_alpha_research_ranking(
        self,
        target_confidence: float = MT5_LAB_TARGET_CONFIDENCE,
    ) -> list[DashboardMT5AlphaResearchReportViewModel]:
        """Retorna ranking final das Alphas pesquisadas pelo Lab."""
        research = self._mt5_research_source_for_reports()
        scenarios = list(getattr(research, "scenario_ranking", []) or [])
        if not scenarios:
            return self._mt5_alpha_research_ranking_from_rows(
                research,
                target_confidence,
            )
        ranking = [
            self._mt5_alpha_research_report_from_scenarios(
                alpha_id,
                scenarios,
                research,
                target_confidence,
            )
            for alpha_id in self._mt5_alpha_library().keys()
        ]
        return sorted(
            ranking,
            key=lambda report: (
                float(getattr(report, "best_confidence", 0.0) or 0.0),
                float(getattr(report, "best_score", 0.0) or 0.0),
                int(getattr(report, "tested_scenarios", 0) or 0),
                str(getattr(report, "status", "") or "") == "APROVADA",
            ),
            reverse=True,
        )

    def _select_mt5_setup_suggestion(
        self,
        scenarios: list[DashboardMT5ScenarioViewModel],
        target_confidence: float,
    ) -> DashboardMT5ScenarioViewModel | None:
        eligible = [
            scenario
            for scenario in scenarios
            if not self._mt5_research_only_parameters(
                dict(getattr(scenario, "parameters", {}) or {})
            )
        ]
        valid = [
            scenario
            for scenario in eligible
            if str(getattr(scenario, "status", "") or "").upper() == "APROVADO"
            and str(getattr(scenario, "decision", "") or "").upper() in {"BUY", "SELL"}
        ]
        if not valid:
            valid = eligible
        if not valid:
            return None
        return max(
            valid,
            key=lambda scenario: (
                float(getattr(scenario, "lab_confidence", 0.0) or 0.0),
                int(getattr(scenario, "lab_confidence_sample_size", 0) or 0),
                float(getattr(scenario, "score", 0.0) or 0.0),
                bool(getattr(scenario, "ict_demo_allowed", False)),
            ),
        )

    def _mt5_setup_suggestion_status(
        self,
        scenario: DashboardMT5ScenarioViewModel,
        target_confidence: float,
    ) -> str:
        if float(getattr(scenario, "lab_confidence", 0.0) or 0.0) >= target_confidence:
            return "SUGERIDO_70"
        return "MAIS_PROXIMO_DE_70"

    def _mt5_research_source_for_reports(
        self,
    ) -> DashboardMT5HeuristicResearchViewModel:
        if (
            type(self)._load_mt5_research_snapshot
            is not DashboardService._load_mt5_research_snapshot
        ):
            return self._load_mt5_research_snapshot() or self.get_mt5_research_constants()
        return self._load_mt5_research_snapshot() or self.get_mt5_research_constants()

    def get_mt5_alpha_research_report(
        self,
        alpha_id: str = "ALPHA001",
        target_confidence: float = MT5_LAB_TARGET_CONFIDENCE,
    ) -> DashboardMT5AlphaResearchReportViewModel:
        """Retorna relatorio tecnico de aprovacao/reprovacao da Alpha."""
        research = self._mt5_research_source_for_reports()
        scenarios = list(getattr(research, "scenario_ranking", []) or [])
        if scenarios:
            return self._mt5_alpha_research_report_from_scenarios(
                alpha_id,
                scenarios,
                research,
                target_confidence,
            )
        reports = self._mt5_alpha_research_ranking_from_rows(
            research,
            target_confidence,
        )
        for report in reports:
            if str(report.alpha_id).upper() == str(alpha_id).upper():
                return report
        return self._mt5_alpha_research_report_from_scenarios(
            alpha_id,
            [],
            research,
            target_confidence,
        )

    def _mt5_alpha_research_ranking_from_rows(
        self,
        research: DashboardMT5HeuristicResearchViewModel,
        target_confidence: float,
    ) -> list[DashboardMT5AlphaResearchReportViewModel]:
        """Monta ranking leve de Alphas usando somente o resumo final rows."""
        rows = list(getattr(research, "rows", []) or [])
        alpha_library = self._mt5_alpha_library()
        reports: list[DashboardMT5AlphaResearchReportViewModel] = []
        for alpha_id in alpha_library.keys():
            alpha_rows = [
                row
                for row in rows
                if str(
                    dict(getattr(row, "final_configuration", {}) or {}).get(
                        "alpha",
                        "ALPHA001",
                    )
                ).upper()
                == str(alpha_id).upper()
            ]
            best_row = max(
                alpha_rows,
                key=lambda row: (
                    float(getattr(row, "confidence", 0.0) or 0.0),
                    float(getattr(row, "score", 0.0) or 0.0),
                ),
                default=None,
            )
            reports.append(
                DashboardMT5AlphaResearchReportViewModel(
                    alpha_id=alpha_id,
                    tested_scenarios=len(alpha_rows),
                    evaluated_pairs=len(
                        {
                            str(getattr(row, "pair", "") or "").upper()
                            for row in alpha_rows
                            if str(getattr(row, "pair", "") or "").strip()
                        }
                    ),
                    best_pair=str(getattr(best_row, "pair", "NONE") or "NONE"),
                    best_timeframe=str(
                        getattr(best_row, "ideal_timeframe", "NONE") or "NONE"
                    ),
                    best_model=str(
                        dict(
                            getattr(best_row, "final_configuration", {}) or {}
                        ).get(
                            "modelo",
                            getattr(best_row, "recommended_heuristic", "NONE"),
                        )
                        if best_row is not None
                        else "NONE"
                    ),
                    best_decision=str(
                        getattr(best_row, "decision", "WAIT") or "WAIT"
                    ),
                    best_score=float(getattr(best_row, "score", 0.0) or 0.0),
                    best_confidence=float(
                        getattr(best_row, "confidence", 0.0) or 0.0
                    ),
                    ict_score=float(getattr(best_row, "ict_score", 0.0) or 0.0),
                    ict_grade=str(getattr(best_row, "ict_grade", "E") or "E"),
                    ict_status=str(
                        getattr(best_row, "ict_status", "REJEITADA")
                        or "REJEITADA"
                    ),
                    ict_usage=str(
                        getattr(best_row, "ict_usage", "Rejeitada.")
                        or "Rejeitada."
                    ),
                    ict_demo_allowed=bool(
                        getattr(best_row, "ict_demo_allowed", False)
                    ),
                    target_confidence=float(target_confidence),
                    status=(
                        "APROVADA"
                        if best_row is not None
                        and float(getattr(best_row, "confidence", 0.0) or 0.0)
                        >= target_confidence
                        else "REJEITADA"
                        if best_row is not None
                        else "SEM_DADOS"
                    ),
                    alpha_name=self._mt5_alpha_name(alpha_id),
                    hypothesis=self._mt5_alpha_hypothesis(alpha_id),
                    used_indicators=self._mt5_alpha_used_indicators(alpha_id),
                    failure_reasons=(
                        []
                        if best_row is not None
                        and float(getattr(best_row, "confidence", 0.0) or 0.0)
                        >= target_confidence
                        else ["Sem evidencia final acima do alvo no resumo rows."]
                    ),
                    recommendations=[
                        "Ranking leve gerado pelo resumo final do Lab."
                    ],
                    source=str(
                        getattr(research, "source", "MT5_RESEARCH_SNAPSHOT_ROWS")
                    ),
                )
            )
        return sorted(
            reports,
            key=lambda report: (
                float(getattr(report, "best_confidence", 0.0) or 0.0),
                float(getattr(report, "best_score", 0.0) or 0.0),
                int(getattr(report, "tested_scenarios", 0) or 0),
                str(getattr(report, "status", "") or "") == "APROVADA",
            ),
            reverse=True,
        )

    def _mt5_alpha_research_report_from_scenarios(
        self,
        alpha_id: str,
        all_scenarios: list[DashboardMT5ScenarioViewModel],
        research: object,
        target_confidence: float,
    ) -> DashboardMT5AlphaResearchReportViewModel:
        scenarios = [
            scenario
            for scenario in all_scenarios
            if str(getattr(scenario, "alpha_id", "ALPHA001")).upper()
            == str(alpha_id).upper()
        ]
        pairs = {
            str(getattr(scenario, "pair", "") or "").upper()
            for scenario in scenarios
            if str(getattr(scenario, "pair", "") or "").strip()
        }
        if not scenarios:
            return DashboardMT5AlphaResearchReportViewModel(
                alpha_id=alpha_id,
                target_confidence=target_confidence,
                status="SEM_DADOS",
                alpha_name=self._mt5_alpha_name(alpha_id),
                hypothesis=self._mt5_alpha_hypothesis(alpha_id),
                used_indicators=self._mt5_alpha_used_indicators(alpha_id),
                failure_reasons=["Nenhum cenario pesquisado para a Alpha."],
                recommendations=["Executar Pesquisa no Lab antes de avaliar a Alpha."],
                source=str(getattr(research, "source", "MT5_RESEARCH_SNAPSHOT")),
            )
        best = self._select_mt5_alpha_report_scenario(
            scenarios,
            target_confidence,
        )
        if best is None:
            return DashboardMT5AlphaResearchReportViewModel(
                alpha_id=alpha_id,
                target_confidence=target_confidence,
                status="SEM_DADOS",
                alpha_name=self._mt5_alpha_name(alpha_id),
                hypothesis=self._mt5_alpha_hypothesis(alpha_id),
                used_indicators=self._mt5_alpha_used_indicators(alpha_id),
                failure_reasons=["Nenhum cenario selecionavel para a Alpha."],
                recommendations=["Executar Pesquisa no Lab antes de avaliar a Alpha."],
                source=str(getattr(research, "source", "MT5_RESEARCH_SNAPSHOT")),
            )
        best_confidence = float(getattr(best, "lab_confidence", 0.0) or 0.0)
        status = (
            "APROVADA"
            if bool(getattr(best, "ict_demo_allowed", False))
            else "REPROVADA"
        )
        failure_reasons = self._mt5_alpha_failure_reasons(
            best,
            scenarios,
            target_confidence,
        )
        return DashboardMT5AlphaResearchReportViewModel(
            alpha_id=str(alpha_id).upper(),
            tested_scenarios=len(scenarios),
            evaluated_pairs=len(pairs),
            best_pair=str(getattr(best, "pair", "NONE")),
            best_timeframe=str(getattr(best, "timeframe", "NONE")),
            best_model=str(getattr(best, "model", "NONE")),
            best_decision=str(getattr(best, "decision", "WAIT")),
            best_score=float(getattr(best, "score", 0.0) or 0.0),
            best_confidence=best_confidence,
            ict_score=float(getattr(best, "ict_score", 0.0) or 0.0),
            ict_grade=str(getattr(best, "ict_grade", "E")),
            ict_status=str(getattr(best, "ict_status", "REJEITADA")),
            ict_usage=str(getattr(best, "ict_usage", "Rejeitada.")),
            ict_demo_allowed=bool(getattr(best, "ict_demo_allowed", False)),
            target_confidence=target_confidence,
            status=status,
            alpha_name=self._mt5_alpha_name(alpha_id),
            hypothesis=self._mt5_alpha_hypothesis(alpha_id),
            used_indicators=self._mt5_alpha_used_indicators(alpha_id),
            failure_reasons=failure_reasons,
            recommendations=self._mt5_alpha_recommendations(status),
            unavailable_evidence=[
                "Walk-forward por cenario",
                "Out-of-sample por cenario",
                "MAE/MFE por cenario",
            ],
            source=str(getattr(research, "source", "MT5_RESEARCH_SNAPSHOT")),
        )

    def _select_mt5_alpha_report_scenario(
        self,
        scenarios: list[DashboardMT5ScenarioViewModel],
        target_confidence: float,
    ) -> DashboardMT5ScenarioViewModel | None:
        """Seleciona melhor evidencia historica para auditoria da Alpha.

        A classificacao final da Alpha nao pode zerar a Confirmacao Historica
        apenas porque o melhor cenario historico ainda nao e operacionalmente
        elegivel. A elegibilidade continua refletida por ICT/status.
        """
        if not scenarios:
            return None
        return max(
            scenarios,
            key=lambda scenario: (
                float(getattr(scenario, "lab_confidence", 0.0) or 0.0) > 0.0,
                float(getattr(scenario, "lab_confidence", 0.0) or 0.0),
                int(getattr(scenario, "lab_confidence_sample_size", 0) or 0),
                float(getattr(scenario, "score", 0.0) or 0.0),
                bool(getattr(scenario, "ict_demo_allowed", False)),
            ),
        )

    def _mt5_alpha_failure_reasons(
        self,
        best: DashboardMT5ScenarioViewModel | None,
        scenarios: list[DashboardMT5ScenarioViewModel],
        target_confidence: float,
    ) -> list[str]:
        reasons: list[str] = []
        if best is None:
            return ["Nenhum melhor cenario selecionavel."]
        best_confidence = float(getattr(best, "lab_confidence", 0.0) or 0.0)
        if best_confidence < target_confidence:
            reasons.append(
                "Nao atingiu confianca minima de certificacao "
                f"({best_confidence:.2%} < {target_confidence:.2%})."
            )
        ict_score = float(getattr(best, "ict_score", 0.0) or 0.0)
        ict_grade = str(getattr(best, "ict_grade", "E"))
        ict_demo_allowed = bool(getattr(best, "ict_demo_allowed", False))
        if not ict_demo_allowed:
            reasons.append(
                f"ICT nao libera Demo ({ict_score:.2f}, classe {ict_grade})."
            )
        reasons.extend(
            str(item)
            for item in tuple(getattr(best, "ict_rejection_reasons", ()) or ())
        )
        approved_pairs = {
            str(getattr(scenario, "pair", "") or "").upper()
            for scenario in scenarios
            if float(getattr(scenario, "lab_confidence", 0.0) or 0.0)
            >= target_confidence
        }
        total_pairs = {
            str(getattr(scenario, "pair", "") or "").upper()
            for scenario in scenarios
            if str(getattr(scenario, "pair", "") or "").strip()
        }
        if len(approved_pairs) < max(1, len(total_pairs) // 2):
            reasons.append("Pouca consistencia entre pares no alvo de confianca.")
        if not reasons:
            reasons.append("Sem motivo critico de reprovacao pelo criterio atual.")
        return reasons

    def _mt5_alpha_recommendations(self, status: str) -> list[str]:
        if status == "APROVADA":
            return [
                "Submeter a Alpha a validacao complementar de drawdown, profit factor e expectancy.",
                "Validar estabilidade fora da amostra antes de liberar constantes para uso operacional.",
            ]
        return [
            "Nao certificar a Alpha para uso operacional.",
            "Criar nova hipotese Alpha com outro comportamento de mercado.",
            "Adicionar evidencias estatisticas completas antes de nova certificacao.",
        ]

    def run_mt5_research_calibration(
        self,
        timeframe: str = "M1",
    ) -> DashboardMT5HeuristicResearchViewModel:
        """Executa calibracao MT5 sob demanda sem afetar o refresh online."""
        configuration = self.configuration_service.get_configuration_data()
        snapshots = [
            self.mt5_market_data_service.load_forex_research_snapshot(
                timeframe=candidate_timeframe,
                count=configuration.quantitative_score_candles_loaded,
            )
            for candidate_timeframe in self._mt5_research_timeframes(
                configuration,
                timeframe,
            )
        ]
        all_pairs = [
            row
            for snapshot in snapshots
            for row in list(getattr(snapshot, "pairs", []) or [])
        ]
        base_data = self.get_dashboard_data()
        pair_calibrations = [
            self._run_mt5_research_for_pair(
                pair,
                snapshots,
                base_data,
                configuration,
            )
            for pair in self._ordered_mt5_research_pairs(all_pairs)
        ]
        calibration = self._combine_mt5_pair_research_calibrations(
            pair_calibrations,
            MT5ForexSignalDashboard(timeframe="MULTI", pairs=all_pairs),
            configuration,
        )
        total_candles = sum(
            int(getattr(row, "received_candles", 0) or 0)
            for row in all_pairs
        )
        calibration = replace(
            calibration,
            last_update=datetime.now(timezone.utc).isoformat(),
            candles_loaded=total_candles,
            timeframe=timeframe,
            source="MT5_RESEARCH_ALPHA_LIBRARY_SEARCH_SPACE_5000",
        )
        object.__setattr__(self, "mt5_research_constants", calibration)
        self._save_mt5_research_snapshot(calibration)
        return calibration

    def run_mt5_research_calibration_for_pair(
        self,
        pair: str,
        timeframe: str = "M1",
    ) -> DashboardMT5HeuristicResearchViewModel:
        """Executa calibracao MT5 sob demanda apenas para um par Forex."""
        configuration = self.configuration_service.get_configuration_data()
        snapshots = [
            self.mt5_market_data_service.load_forex_research_snapshot(
                timeframe=candidate_timeframe,
                count=configuration.quantitative_score_candles_loaded,
            )
            for candidate_timeframe in self._mt5_research_timeframes(
                configuration,
                timeframe,
            )
        ]
        base_data = self.get_dashboard_data()
        calibration = self._run_mt5_research_for_pair(
            str(pair or "").upper(),
            snapshots,
            base_data,
            configuration,
        )
        pair_rows = [
            row
            for snapshot in snapshots
            for row in list(getattr(snapshot, "pairs", []) or [])
            if str(getattr(row, "pair", "") or "").upper()
            == str(pair or "").upper()
        ]
        calibration = replace(
            calibration,
            last_update=datetime.now(timezone.utc).isoformat(),
            candles_loaded=sum(
                int(getattr(row, "received_candles", 0) or 0)
                for row in pair_rows
            ),
            timeframe=timeframe,
            source="MT5_RESEARCH_ALPHA_LIBRARY_SINGLE_PAIR_SEARCH_SPACE_5000",
            message=(
                "Calibracao MT5 somente leitura executada para um par Forex. "
                "Nao autoriza operacao real."
            ),
        )
        object.__setattr__(self, "mt5_research_constants", calibration)
        self._save_mt5_research_snapshot(calibration)
        return calibration

    def _run_mt5_research_for_pair(
        self,
        pair: str,
        snapshots: list[MT5ForexSignalDashboard],
        base_data: DashboardData,
        configuration: ConfigurationData,
    ) -> DashboardMT5HeuristicResearchViewModel:
        pair_key = str(pair).upper()
        pair_rows = [
            row
            for snapshot in snapshots
            for row in list(getattr(snapshot, "pairs", []) or [])
            if str(getattr(row, "pair", "") or "").upper() == pair_key
        ]
        pair_snapshot = replace(
            snapshots[0],
            timeframe="MULTI",
            pairs=pair_rows,
        ) if snapshots else MT5ForexSignalDashboard(timeframe="MULTI", pairs=[])
        research_data = replace(
            base_data,
            mt5_forex_signals=pair_snapshot,
            configuration_data=configuration,
        )
        try:
            return self._to_view_model_mt5_heuristic_research(research_data)
        finally:
            self._clear_mt5_scenario_caches(pair_key)

    def _combine_mt5_pair_research_calibrations(
        self,
        pair_calibrations: list[DashboardMT5HeuristicResearchViewModel],
        forex: MT5ForexSignalDashboard,
        configuration: ConfigurationData,
    ) -> DashboardMT5HeuristicResearchViewModel:
        rows = [
            row
            for calibration in pair_calibrations
            for row in list(getattr(calibration, "rows", []) or [])
        ]
        scenario_ranking = sorted(
            [
                scenario
                for calibration in pair_calibrations
                for scenario in list(getattr(calibration, "scenario_ranking", []) or [])
            ],
            key=lambda scenario: (
                -float(scenario.score),
                str(scenario.pair),
                str(scenario.timeframe),
                str(scenario.model),
            ),
        )
        best_scenarios = self._best_mt5_scenarios_by_pair(scenario_ranking)
        if not rows:
            return DashboardMT5HeuristicResearchViewModel(
                rows=[],
                scenario_ranking=scenario_ranking,
                best_scenarios_by_market=best_scenarios,
                status="SEM_DADOS",
                timeframe=str(getattr(forex, "timeframe", "M1")),
                source="MT5_RESEARCH_SNAPSHOT",
                message=(
                    "Nenhum snapshot MT5 carregado para calibracao. Execute "
                    "Pesquisa MT5 no Research Lab."
                ),
            )
        ranked = [
            row
            for row in rows
            if row.status == "APROVADO" and row.recommended_heuristic != "WAIT_NO_EDGE"
        ]
        if not ranked:
            return DashboardMT5HeuristicResearchViewModel(
                rows=rows,
                scenario_ranking=scenario_ranking,
                best_scenarios_by_market=best_scenarios,
                status="SEM_HEURISTICA_APROVADA",
                timeframe=str(getattr(forex, "timeframe", "M1")),
                candles_loaded=sum(
                    int(getattr(row, "received_candles", 0) or 0)
                    for row in list(getattr(forex, "pairs", []) or [])
                ),
                source="MT5_RESEARCH_SNAPSHOT",
                message=(
                    "Nenhuma heuristica MT5 passou nos criterios minimos "
                    "da calibracao sob demanda."
                ),
            )
        best = max(
            ranked,
            key=self._mt5_research_row_rank,
        )
        best_scenario = next(
            (
                scenario
                for scenario in best_scenarios
                if scenario.pair == best.pair
                and scenario.timeframe == best.timeframe
                and scenario.model == best.recommended_heuristic
                and scenario.decision == best.decision
                and str(scenario.parameters.get("alpha", "")).upper()
                == str(best.final_configuration.get("alpha", "")).upper()
            ),
            None,
        )
        source_row = self._find_mt5_forex_row(forex, best.pair)
        return DashboardMT5HeuristicResearchViewModel(
            rows=rows,
            scenario_ranking=scenario_ranking,
            best_scenarios_by_market=best_scenarios,
            best_scenario=best_scenario,
            best_pair=best.pair,
            best_heuristic=best.recommended_heuristic,
            best_score=best.score,
            best_decision=best.decision,
            best_confidence=best.confidence,
            winner_configuration=self._winner_model_configuration(
                configuration,
                best.recommended_heuristic,
            ),
            winner_score_breakdown=dict(best.score_breakdown),
            winner_diagnostics=list(best.diagnostics),
            winner_research_configuration=self._winner_research_configuration(
                configuration,
                source_row,
                best,
                best_scenario,
            ),
            status="RESEARCH_ONLY",
            timeframe=str(getattr(forex, "timeframe", "M1")),
            candles_loaded=sum(
                int(getattr(row, "received_candles", 0) or 0)
                for row in list(getattr(forex, "pairs", []) or [])
            ),
            source="MT5_RESEARCH_SNAPSHOT",
            message=(
                "Calibracao MT5 somente leitura. O resultado gera constantes "
                "para a heuristica online e nao autoriza operacao real."
            ),
        )

    def _mt5_research_timeframes(
        self,
        configuration: ConfigurationData,
        selected_timeframe: str,
    ) -> tuple[str, ...]:
        if str(selected_timeframe or "").upper() == "MULTI":
            configured_multi = tuple(
                str(item).upper()
                for item in getattr(configuration, "timeframe_optimizer_timeframes", ())
                if str(item).strip()
            )
            return configured_multi or ("M1",)
        if (
            os.getenv("TRADERIA_MT5_RESEARCH_HISTORY_ALL_TIMEFRAMES", "0").strip()
            != "1"
        ):
            return (str(selected_timeframe or "M1").upper(),)
        configured = tuple(
            str(item).upper()
            for item in getattr(configuration, "timeframe_optimizer_timeframes", ())
            if str(item).strip()
        )
        values = (str(selected_timeframe or "M1").upper(), *configured)
        return tuple(dict.fromkeys(values))

    def _mt5_research_snapshot_path(self) -> Path:
        return Path(".traderia") / "mt5_research_snapshot.json"

    def _mt5_research_experimental_snapshot_path(self, label: str) -> Path:
        safe_label = str(label or "experimental").strip().lower().replace(" ", "_")
        return (
            Path(".traderia")
            / "research"
            / f"mt5_research_snapshot_{safe_label}_experimental.json"
        )

    def _mt5_research_runtime_index_path(self) -> Path:
        return self._mt5_research_snapshot_path().with_name(
            "mt5_research_runtime_index.json"
        )

    def _mt5_research_history_snapshot_path(self) -> Path:
        return Path(".traderia") / "mt5_research_history_snapshot.json"

    def mt5_research_history_database_path(self) -> Path:
        """Banco local do historico MT5 usado pelo Lab."""
        return Path(".traderia") / "traderia_mt5_history.sqlite"

    def get_mt5_research_history_database_path(self) -> str:
        """Retorna o caminho absoluto do banco local do historico MT5."""
        return str(self.mt5_research_history_database_path().resolve())

    def get_model28_forward_validation_report(self) -> dict[str, Any]:
        """Le a ultima validacao forward sem consultar MT5 nem recalcular Replay."""
        return self._model28_forward_validation_service().load_report()

    def update_model28_forward_validation_data(
        self,
        progress_callback: Any = None,
    ) -> dict[str, Any]:
        """Atualiza sob demanda somente candles M5 fechados posteriores ao corte."""
        return self._model28_forward_validation_service().update(
            progress_callback=progress_callback,
        )

    def _model28_forward_validation_service(
        self,
    ) -> Model28ForwardValidationService:
        markets = (
            "XAUUSD",
            *(symbol for symbol in MT5_RESEARCH_MARKETS if symbol != "XAUUSD"),
        )
        return Model28ForwardValidationService(
            self.mt5_market_data_service.provider,
            markets=markets,
        )

    def get_model_exit_research(self) -> dict[str, Any]:
        """Load the precomputed M8-M10 stop/target study for Replay only."""
        target = (
            Path(".traderia")
            / "research"
            / "model8_10_stop_target_research.json"
        )
        if not target.exists():
            return {}
        try:
            payload = json.loads(target.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return {}
        return payload if isinstance(payload, dict) else {}

    def list_mt5_research_replay_scenarios(
        self,
    ) -> list[DashboardMT5ScenarioViewModel]:
        """Lista os vencedores por par que podem ser comprovados no Replay."""
        research = self._load_mt5_research_runtime_index()
        if not list(getattr(research, "best_scenarios_by_market", []) or []):
            research = self._load_mt5_research_snapshot()
        if research is None:
            return []
        return sorted(
            list(getattr(research, "best_scenarios_by_market", []) or []),
            key=lambda scenario: (
                str(getattr(scenario, "pair", "") or ""),
                str(getattr(scenario, "timeframe", "") or ""),
            ),
        )

    def get_mt5_research_replay_proof(
        self,
        pair: str,
    ) -> DashboardMT5LabReplayProofViewModel:
        """Executa sob demanda a prova do vencedor de um par nos candles salvos."""
        pair_key = str(pair or "").upper().strip()
        research = self._load_mt5_research_snapshot()
        if research is None:
            raise ValueError("Snapshot do Research Lab nao encontrado.")
        scenario = next(
            (
                item
                for item in list(
                    getattr(research, "best_scenarios_by_market", []) or []
                )
                if str(getattr(item, "pair", "") or "").upper() == pair_key
            ),
            None,
        )
        if scenario is None:
            raise ValueError(f"Recomendacao do Lab nao encontrada para {pair_key}.")

        timeframe = str(getattr(scenario, "timeframe", "") or "").upper()
        try:
            row, candles, history_metadata = (
                self._load_mt5_research_replay_market_from_database(
                    pair_key,
                    timeframe,
                )
            )
        except sqlite3.Error as exc:
            raise DashboardServiceError(
                "Falha ao consultar o historico local do Research Lab."
            ) from exc
        if row is None or not candles:
            raise ValueError(
                f"Historico bruto {pair_key}/{timeframe} nao encontrado no banco local."
            )

        parameters: dict[str, object] = {
            "modelo": str(getattr(scenario, "model", "") or ""),
            "alpha": str(getattr(scenario, "alpha_id", "") or ""),
            **dict(getattr(scenario, "parameters", {}) or {}),
        }
        minimum = self._scenario_evidence_minimum_candles(
            str(getattr(scenario, "model", "") or ""),
            parameters,
        )
        trades: list[DashboardMT5LabReplayTradeViewModel] = []
        last_exit_index = -1
        try:
            triggers = self._mt5_scenario_entry_triggers(
                row,
                candles,
                str(getattr(scenario, "model", "") or ""),
                parameters,
                minimum,
            )
            for entry_index, direction, snapshot in triggers:
                if entry_index <= last_exit_index:
                    continue
                trade = self._mt5_initial_plan_replay_trade(
                    candles,
                    entry_index,
                    direction,
                    snapshot,
                    parameters,
                )
                if trade is None:
                    break
                trades.append(replace(trade, trade_number=len(trades) + 1))
                last_exit_index = trade.exit_index
        finally:
            self._clear_mt5_scenario_caches(pair_key)

        returns = [trade.return_fraction for trade in trades]
        evidence = self._mt5_scenario_evidence_from_returns(
            returns,
            source="SCENARIO_TRADE_PLAN_REPLAY_V2",
        )
        dataset_sha256 = self._mt5_research_replay_dataset_sha256(
            pair_key,
            timeframe,
            candles,
        )
        execution_sha256 = self._mt5_research_replay_execution_sha256(
            scenario,
            dataset_sha256,
            trades,
        )
        expected_candles = self.get_mt5_research_history_candle_count()
        verification_messages = self._mt5_research_replay_verification_messages(
            scenario,
            evidence,
            candle_count=len(candles),
            expected_candle_count=expected_candles,
        )
        generated_at = datetime.now(timezone.utc).isoformat()
        proof_path = self._mt5_research_replay_proof_path(
            pair_key,
            timeframe,
            str(getattr(scenario, "alpha_id", "ALPHA")),
        )
        proof = DashboardMT5LabReplayProofViewModel(
            status="GERADA",
            verification_status=(
                "CONFERE_COM_SNAPSHOT"
                if not verification_messages
                else "DIVERGE_DO_SNAPSHOT"
            ),
            verification_messages=tuple(verification_messages),
            pair=pair_key,
            timeframe=timeframe,
            alpha_id=str(getattr(scenario, "alpha_id", "N/D") or "N/D"),
            alpha_model=str(getattr(scenario, "model", "N/D") or "N/D"),
            snapshot_beta_id=str(
                getattr(scenario, "beta_id", "BETA001") or "BETA001"
            ),
            stop_management=str(
                parameters.get("stop_management", "FIXED_STOP") or "FIXED_STOP"
            ),
            scenario_status=str(
                getattr(scenario, "status", "REJEITADO") or "REJEITADO"
            ),
            certification_status=str(
                getattr(scenario, "ict_status", "REJEITADA") or "REJEITADA"
            ),
            ict_score=float(getattr(scenario, "ict_score", 0.0) or 0.0),
            parameters={str(key): str(value) for key, value in parameters.items()},
            source=evidence.source,
            snapshot_updated_at=str(
                getattr(research, "last_update", "N/D") or "N/D"
            ),
            history_updated_at=str(
                history_metadata.get("last_update", "N/D") or "N/D"
            ),
            generated_at=generated_at,
            expected_candle_count=expected_candles,
            candle_count=len(candles),
            first_candle_time=str(getattr(candles[0], "data", "N/D")),
            last_candle_time=str(getattr(candles[-1], "data", "N/D")),
            dataset_sha256=dataset_sha256,
            execution_sha256=execution_sha256,
            snapshot_sample_size=int(
                getattr(scenario, "lab_confidence_sample_size", 0) or 0
            ),
            snapshot_win_rate=float(
                getattr(scenario, "lab_confidence", 0.0) or 0.0
            ),
            snapshot_profit_factor=float(
                getattr(scenario, "lab_confidence_profit_factor", 0.0) or 0.0
            ),
            snapshot_expectancy=float(
                getattr(scenario, "lab_confidence_expectancy", 0.0) or 0.0
            ),
            snapshot_max_drawdown=float(
                getattr(scenario, "lab_confidence_max_drawdown", 0.0) or 0.0
            ),
            replay_sample_size=evidence.sample_size,
            replay_win_rate=evidence.win_rate,
            replay_profit_factor=evidence.profit_factor,
            replay_expectancy=evidence.avg_return,
            replay_max_drawdown=evidence.max_drawdown,
            candles=[
                DashboardMT5CandleViewModel(
                    timestamp=str(getattr(candle, "data", "N/D")),
                    open=float(getattr(candle, "abertura", 0.0) or 0.0),
                    high=float(getattr(candle, "maxima", 0.0) or 0.0),
                    low=float(getattr(candle, "minima", 0.0) or 0.0),
                    close=float(getattr(candle, "fechamento", 0.0) or 0.0),
                    volume=int(getattr(candle, "volume", 0) or 0),
                )
                for candle in candles
            ],
            trades=trades,
            proof_path=str(proof_path.resolve()),
        )
        self._save_mt5_research_replay_proof(proof)
        return proof

    def _load_mt5_research_replay_market_from_database(
        self,
        pair: str,
        timeframe: str,
    ) -> tuple[MT5ForexSignalRow | None, list[Candle], dict[str, str]]:
        database_path = self.mt5_research_history_database_path()
        if not database_path.exists():
            return None, [], {}
        with sqlite3.connect(database_path, timeout=10.0) as connection:
            pair_record = connection.execute(
                """
                SELECT payload_json
                FROM mt5_history_pairs
                WHERE pair = ? AND timeframe = ?
                """,
                (pair, timeframe),
            ).fetchone()
            candle_records = connection.execute(
                """
                SELECT candle_time, open, high, low, close, volume
                FROM mt5_history_candles
                WHERE pair = ? AND timeframe = ?
                ORDER BY candle_time ASC
                """,
                (pair, timeframe),
            ).fetchall()
            metadata = {
                str(key): str(value)
                for key, value in connection.execute(
                    "SELECT key, value FROM mt5_history_metadata"
                ).fetchall()
            }
        if pair_record is None:
            return None, [], metadata
        try:
            payload = json.loads(str(pair_record[0]))
        except (TypeError, json.JSONDecodeError):
            return None, [], metadata
        allowed_fields = {item.name for item in dataclass_fields(MT5ForexSignalRow)}
        row = MT5ForexSignalRow(
            **{
                key: value
                for key, value in dict(payload).items()
                if key in allowed_fields
            }
        )
        candles = [
            Candle(
                data=str(record[0]),
                abertura=float(record[1]),
                maxima=float(record[2]),
                minima=float(record[3]),
                fechamento=float(record[4]),
                volume=int(record[5]),
            )
            for record in candle_records
        ]
        return row, candles, metadata

    def _mt5_research_replay_dataset_sha256(
        self,
        pair: str,
        timeframe: str,
        candles: list[object],
    ) -> str:
        digest = hashlib.sha256()
        digest.update(f"{pair}|{timeframe}\n".encode("utf-8"))
        for candle in candles:
            line = "|".join(
                (
                    str(getattr(candle, "data", "")),
                    format(float(getattr(candle, "abertura", 0.0) or 0.0), ".12g"),
                    format(float(getattr(candle, "maxima", 0.0) or 0.0), ".12g"),
                    format(float(getattr(candle, "minima", 0.0) or 0.0), ".12g"),
                    format(float(getattr(candle, "fechamento", 0.0) or 0.0), ".12g"),
                    str(int(getattr(candle, "volume", 0) or 0)),
                )
            )
            digest.update(f"{line}\n".encode("utf-8"))
        return digest.hexdigest()

    def _mt5_research_replay_execution_sha256(
        self,
        scenario: DashboardMT5ScenarioViewModel,
        dataset_sha256: str,
        trades: list[DashboardMT5LabReplayTradeViewModel],
    ) -> str:
        payload = {
            "dataset_sha256": dataset_sha256,
            "pair": scenario.pair,
            "timeframe": scenario.timeframe,
            "alpha_id": scenario.alpha_id,
            "model": scenario.model,
            "parameters": dict(scenario.parameters),
            "trades": [asdict(trade) for trade in trades],
        }
        return hashlib.sha256(
            json.dumps(
                payload,
                ensure_ascii=False,
                sort_keys=True,
                separators=(",", ":"),
            ).encode("utf-8")
        ).hexdigest()

    def _mt5_research_replay_verification_messages(
        self,
        scenario: DashboardMT5ScenarioViewModel,
        evidence: MT5ScenarioHistoricalEvidence,
        *,
        candle_count: int,
        expected_candle_count: int,
    ) -> list[str]:
        messages: list[str] = []
        if candle_count != expected_candle_count:
            messages.append(
                f"Candles: replay={candle_count}, esperado={expected_candle_count}."
            )
        comparisons = (
            (
                "Trades",
                float(evidence.sample_size),
                float(getattr(scenario, "lab_confidence_sample_size", 0) or 0),
                0.0,
            ),
            (
                "Win rate",
                evidence.win_rate,
                float(getattr(scenario, "lab_confidence", 0.0) or 0.0),
                1e-9,
            ),
            (
                "Profit Factor",
                evidence.profit_factor,
                float(
                    getattr(scenario, "lab_confidence_profit_factor", 0.0) or 0.0
                ),
                1e-9,
            ),
            (
                "Expectancy",
                evidence.avg_return,
                float(
                    getattr(scenario, "lab_confidence_expectancy", 0.0) or 0.0
                ),
                1e-9,
            ),
            (
                "Drawdown",
                evidence.max_drawdown,
                float(
                    getattr(scenario, "lab_confidence_max_drawdown", 0.0) or 0.0
                ),
                1e-9,
            ),
        )
        for label, replay_value, snapshot_value, tolerance in comparisons:
            if math.isinf(replay_value) and math.isinf(snapshot_value):
                continue
            if not math.isclose(
                replay_value,
                snapshot_value,
                rel_tol=tolerance,
                abs_tol=tolerance,
            ):
                messages.append(
                    f"{label}: replay={replay_value:.10g}, "
                    f"snapshot={snapshot_value:.10g}."
                )
        return messages

    def _mt5_research_replay_proof_path(
        self,
        pair: str,
        timeframe: str,
        alpha_id: str,
    ) -> Path:
        safe_name = "_".join(
            item.upper().replace(" ", "_")
            for item in (pair, timeframe, alpha_id)
        )
        return Path(".traderia") / "research" / "replay_proofs" / f"{safe_name}.json"

    def _save_mt5_research_replay_proof(
        self,
        proof: DashboardMT5LabReplayProofViewModel,
    ) -> None:
        target = Path(proof.proof_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        payload = asdict(proof)
        payload["candles"] = {
            "database_path": self.get_mt5_research_history_database_path(),
            "pair": proof.pair,
            "timeframe": proof.timeframe,
            "count": proof.candle_count,
            "dataset_sha256": proof.dataset_sha256,
        }
        temporary = target.with_suffix(f"{target.suffix}.tmp")
        temporary.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        temporary.replace(target)

    def get_mt5_research_history_candle_count(self) -> int:
        """Retorna quantas velas o historico MT5 do Lab deve buscar."""
        configuration = self.configuration_service.get_configuration_data()
        return self._mt5_research_history_candle_count(configuration)

    def _mt5_research_history_candle_count(
        self,
        configuration: ConfigurationData,
    ) -> int:
        configured_limit = max(
            int(
                getattr(
                    configuration,
                    "quantitative_score_candles_loaded",
                    5000,
                )
                or 5000
            ),
            1,
        )
        try:
            override = os.getenv("TRADERIA_MT5_RESEARCH_HISTORY_CANDLES", "").strip()
            configured = int(override) if override else configured_limit
        except ValueError:
            configured = configured_limit
        configured = max(1, configured)
        return min(configured, configured_limit)

    def get_mt5_research_history_last_update(self) -> str:
        """Retorna a data da ultima atualizacao do historico bruto MT5."""
        target = self._mt5_research_history_snapshot_path()
        if not target.exists():
            return "N/D"
        try:
            payload = json.loads(target.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return "N/D"
        return str(
            payload.get("last_update")
            or payload.get("last_mt5_read")
            or payload.get("last_research_update")
            or "N/D"
        )

    def update_mt5_research_history(
        self,
        timeframe: str = "M1",
    ) -> MT5ForexSignalDashboard:
        """Atualiza somente o historico bruto MT5 usado pelo Research Lab."""
        return self._update_mt5_research_history(timeframe=timeframe)

    def _update_mt5_research_history(
        self,
        timeframe: str = "M1",
        progress_callback: object | None = None,
        symbols: tuple[str, ...] | None = None,
    ) -> MT5ForexSignalDashboard:
        """Atualiza o historico MT5 com notificacao opcional de progresso."""
        configuration = self.configuration_service.get_configuration_data()
        timeframes = self._mt5_research_timeframes(configuration, timeframe)
        candle_count = self._mt5_research_history_candle_count(configuration)
        research_symbols = tuple(
            str(symbol or "").upper()
            for symbol in (symbols or SUPPORTED_MT5_SYMBOLS)
            if str(symbol or "").strip()
        )
        stored_history = (
            self._load_mt5_research_history_snapshot() if symbols else None
        )
        preloaded_by_timeframe: dict[str, dict[str, dict[str, Any]]] | None = None
        research_batch_reader = getattr(
            self.mt5_market_data_service.provider,
            "get_research_batch",
            None,
        )
        if len(timeframes) > 1 and callable(research_batch_reader):
            if callable(progress_callback):
                progress_callback(
                    {
                        "phase": "history_batch_started",
                        "index": 0,
                        "total": len(timeframes),
                        "timeframe": "MULTI",
                    }
                )
            try:
                preloaded_by_timeframe = research_batch_reader(
                    list(research_symbols),
                    {
                        candidate: self.mt5_market_data_service._timeframe_value(
                            candidate
                        )
                        for candidate in timeframes
                    },
                    candle_count,
                )
            except Exception:  # noqa: BLE001 - ponte MT5 preserva snapshot anterior
                preloaded_by_timeframe = {}
        snapshots = []
        total_timeframes = len(timeframes)
        for index, candidate_timeframe in enumerate(timeframes, start=1):
            if callable(progress_callback):
                progress_callback(
                    {
                        "phase": "history_timeframe_started",
                        "index": index,
                        "total": total_timeframes,
                        "timeframe": candidate_timeframe,
                    }
                )
            snapshot = self.mt5_market_data_service.load_forex_research_snapshot(
                timeframe=candidate_timeframe,
                count=candle_count,
                preloaded_market_data=(
                    preloaded_by_timeframe.get(candidate_timeframe, {})
                    if preloaded_by_timeframe is not None
                    else None
                ),
                symbols=research_symbols,
            )
            snapshots.append(snapshot)
            if callable(progress_callback):
                progress_callback(
                    {
                        "phase": "history_timeframe_finished",
                        "index": index,
                        "total": total_timeframes,
                        "timeframe": candidate_timeframe,
                        "received_candles": sum(
                            int(getattr(row, "received_candles", 0) or 0)
                            for row in list(getattr(snapshot, "pairs", []) or [])
                        ),
                        "status": str(
                            getattr(snapshot, "safe_mode_status", "")
                            or getattr(snapshot, "connection_status", "N/D")
                        ),
                    }
                )
        if callable(progress_callback):
            progress_callback(
                {
                    "phase": "history_snapshot_saving",
                    "index": total_timeframes,
                    "total": total_timeframes,
                    "timeframe": "MULTI",
                }
            )
        all_pairs = [
            row
            for snapshot in snapshots
            for row in list(getattr(snapshot, "pairs", []) or [])
        ]
        if stored_history is not None:
            replaced_keys = {
                (
                    str(getattr(row, "pair", "") or "").upper(),
                    str(getattr(row, "timeframe", "") or "").upper(),
                )
                for row in all_pairs
            }
            preserved_pairs = [
                row
                for row in list(getattr(stored_history, "pairs", []) or [])
                if (
                    str(getattr(row, "pair", "") or "").upper(),
                    str(getattr(row, "timeframe", "") or "").upper(),
                )
                not in replaced_keys
            ]
            all_pairs = preserved_pairs + all_pairs
        history = MT5ForexSignalDashboard(
            connection_status=self._combined_mt5_connection_status(snapshots),
            server=self._first_non_empty_attr(snapshots, "server", "N/D"),
            account=self._first_non_empty_attr(snapshots, "account", "N/D"),
            account_type=self._first_non_empty_attr(
                snapshots,
                "account_type",
                "N/D",
            ),
            timeframe="MULTI",
            pairs=all_pairs,
            available_pairs=sorted(
                {
                    str(pair or "")
                    for snapshot in snapshots
                    for pair in list(getattr(snapshot, "available_pairs", []) or [])
                    if str(pair or "")
                }
                | set(
                    list(getattr(stored_history, "available_pairs", []) or [])
                    if stored_history is not None
                    else []
                )
            ),
            unavailable_pairs=sorted(
                {
                    str(pair or "")
                    for snapshot in snapshots
                    for pair in list(getattr(snapshot, "unavailable_pairs", []) or [])
                    if str(pair or "")
                }
            ),
            message="Historico MT5 de pesquisa atualizado em modo read-only.",
            connection_health=self._first_non_empty_attr(
                snapshots,
                "connection_health",
                "OFFLINE",
            ),
            connection_health_icon=self._first_non_empty_attr(
                snapshots,
                "connection_health_icon",
                "OFFLINE",
            ),
            last_update=datetime.now(timezone.utc).isoformat(),
            last_mt5_read=self._first_non_empty_attr(snapshots, "last_mt5_read", ""),
            last_candle_time=self._first_non_empty_attr(
                snapshots,
                "last_candle_time",
                "N/D",
            ),
            last_research_update=datetime.now(timezone.utc).isoformat(),
            research_cache_status="RESEARCH_HISTORY_SNAPSHOT",
            research_refresh_duration_ms=sum(
                float(getattr(snapshot, "research_refresh_duration_ms", 0.0) or 0.0)
                for snapshot in snapshots
            ),
            latency_breakdown={
                "provider_read_ms": sum(
                    float(
                        (getattr(snapshot, "latency_breakdown", {}) or {}).get(
                            "provider_read_ms",
                            0.0,
                        )
                    )
                    for snapshot in snapshots
                ),
                "features_ms": sum(
                    float(
                        (getattr(snapshot, "latency_breakdown", {}) or {}).get(
                            "features_ms",
                            0.0,
                        )
                    )
                    for snapshot in snapshots
                ),
            },
            mt5_safe_mode=True,
            safe_mode_message=(
                "Historico MT5 bruto salvo para calculos posteriores do Lab."
            ),
            safe_mode_source="MT5_RESEARCH_HISTORY",
            safe_mode_status=self._combined_mt5_connection_status(snapshots),
            safe_mode_received_candles=sum(
                int(getattr(row, "received_candles", 0) or 0)
                for row in all_pairs
            ),
            safe_mode_last_price=self._latest_mt5_history_price(all_pairs),
            safe_mode_error="; ".join(
                str(getattr(snapshot, "safe_mode_error", "") or "")
                for snapshot in snapshots
                if str(getattr(snapshot, "safe_mode_error", "") or "")
            ),
        )
        if int(getattr(history, "safe_mode_received_candles", 0) or 0) <= 0:
            stored_history = self._load_mt5_research_history_snapshot()
            if (
                stored_history is not None
                and int(getattr(stored_history, "safe_mode_received_candles", 0) or 0)
                > 0
            ):
                return replace(
                    stored_history,
                    message=(
                        "MT5 nao retornou candles nesta tentativa; ultimo "
                        "historico valido foi preservado."
                    ),
                )
        self._save_mt5_research_history_snapshot(history)
        return history

    def update_mt5_research_calculations(
        self,
        timeframe: str = "M1",
    ) -> DashboardMT5HeuristicResearchViewModel:
        """Recalcula o Lab usando o historico bruto salvo quando disponivel."""
        return self._update_mt5_research_calculations(timeframe=timeframe)

    def update_mt5_research_calculations_rr3_experimental(
        self,
        timeframe: str = "M1",
        progress_callback: object | None = None,
    ) -> DashboardMT5HeuristicResearchViewModel:
        """Gera um snapshot experimental RR3 sem alterar o snapshot operacional."""
        history = self._load_mt5_research_history_snapshot()
        if history is None or not list(getattr(history, "pairs", []) or []):
            return self._mt5_local_research_snapshot_or_empty(
                "Historico local do Lab indisponivel; RR3 experimental nao gerado."
            )
        if (
            not self._mt5_research_history_has_candle_cache(history)
            and not self._mt5_research_history_has_usable_rows(history)
        ):
            return self._mt5_local_research_snapshot_or_empty(
                "Historico local sem cache de candles; RR3 experimental nao gerado."
            )
        calibration = self._run_mt5_research_calibration_from_history(
            history,
            timeframe=timeframe,
            source="MT5_RESEARCH_RR3_EXPERIMENTAL_FROM_HISTORY",
            progress_callback=progress_callback,
            persist_operational=False,
        )
        experimental = self._mt5_research_experimental_rr_snapshot(
            calibration,
            target_rr=3.0,
        )
        self._save_mt5_research_experimental_snapshot(experimental, "rr3")
        return experimental

    def _update_mt5_research_calculations(
        self,
        timeframe: str = "M1",
        progress_callback: object | None = None,
    ) -> DashboardMT5HeuristicResearchViewModel:
        """Recalcula o Lab com notificacao opcional de progresso."""
        history = self._load_mt5_research_history_snapshot()
        if history is None or not list(getattr(history, "pairs", []) or []):
            return self._mt5_local_research_snapshot_or_empty(
                "Historico local do Lab indisponivel; usando ultimo resultado local."
            )
        if (
            not self._mt5_research_history_has_candle_cache(history)
            and not self._mt5_research_history_has_usable_rows(history)
        ):
            if os.getenv("TRADERIA_MT5_LAB_ALLOW_LIVE_RECALC", "0").strip() == "1":
                return self.run_mt5_research_calibration(timeframe=timeframe)
            return self._mt5_local_research_snapshot_or_empty(
                "Historico local sem cache de candles; usando ultimo resultado local."
            )
        return self._run_mt5_research_calibration_from_history(
            history,
            timeframe=timeframe,
            source="MT5_RESEARCH_CALCULATED_FROM_HISTORY_SNAPSHOT",
            progress_callback=progress_callback,
        )

    def _mt5_local_research_snapshot_or_empty(
        self,
        message: str,
    ) -> DashboardMT5HeuristicResearchViewModel:
        research = self._load_mt5_research_snapshot()
        if research is None:
            return replace(
                self.mt5_research_constants,
                status="SEM_CALIBRACAO_LOCAL",
                message=message,
                source="TRADERIANOVO_LOCAL_LAB",
            )
        research = replace(
            research,
            message=message,
            source="TRADERIANOVO_LOCAL_LAB",
        )
        object.__setattr__(self, "mt5_research_constants", research)
        return research

    def _run_mt5_research_calibration_from_history(
        self,
        history: MT5ForexSignalDashboard,
        timeframe: str = "M1",
        source: str = "MT5_RESEARCH_CALCULATED_FROM_HISTORY_SNAPSHOT",
        progress_callback: object | None = None,
        persist_operational: bool = True,
    ) -> DashboardMT5HeuristicResearchViewModel:
        configuration = self.configuration_service.get_configuration_data()
        all_pairs = list(getattr(history, "pairs", []) or [])
        rows_by_timeframe: dict[str, list[MT5ForexSignalRow]] = {}
        for row in all_pairs:
            row_timeframe = str(getattr(row, "timeframe", timeframe) or timeframe)
            rows_by_timeframe.setdefault(row_timeframe, []).append(row)
        snapshots = [
            MT5ForexSignalDashboard(
                connection_status=getattr(history, "connection_status", "CONNECTED"),
                timeframe=row_timeframe,
                pairs=rows,
                available_pairs=[
                    str(getattr(row, "pair", "") or "")
                    for row in rows
                    if str(getattr(row, "pair", "") or "")
                ],
                message="Historico MT5 bruto reutilizado para recalculo do Lab.",
                last_update=str(getattr(history, "last_update", "") or ""),
                last_mt5_read=str(getattr(history, "last_mt5_read", "") or ""),
                research_cache_status="RESEARCH_HISTORY_SNAPSHOT",
            )
            for row_timeframe, rows in rows_by_timeframe.items()
        ]
        base_data = self.get_dashboard_data()
        ordered_pairs = self._ordered_mt5_research_pairs(all_pairs)
        pair_calibrations = []
        total_pairs = len(ordered_pairs)
        for index, pair in enumerate(ordered_pairs, start=1):
            if callable(progress_callback):
                progress_callback(
                    {
                        "phase": "calculation_pair_started",
                        "index": index,
                        "total": total_pairs,
                        "pair": pair,
                    }
                )
            pair_calibrations.append(
                self._run_mt5_research_for_pair(
                pair,
                snapshots,
                base_data,
                configuration,
            )
            )
            if callable(progress_callback):
                progress_callback(
                    {
                        "phase": "calculation_pair_finished",
                        "index": index,
                        "total": total_pairs,
                        "pair": pair,
                    }
                )
        calibration = self._combine_mt5_pair_research_calibrations(
            pair_calibrations,
            history,
            configuration,
        )
        total_candles = sum(
            int(getattr(row, "received_candles", 0) or 0)
            for row in all_pairs
        )
        calibration = replace(
            calibration,
            last_update=datetime.now(timezone.utc).isoformat(),
            candles_loaded=total_candles,
            timeframe=timeframe,
            source=source,
            message=(
                "Calculos do Research Lab atualizados a partir do historico "
                "MT5 bruto salvo."
            ),
        )
        if persist_operational:
            object.__setattr__(self, "mt5_research_constants", calibration)
            self._save_mt5_research_snapshot(calibration)
        return calibration

    def _save_mt5_research_history_snapshot(
        self,
        history: MT5ForexSignalDashboard,
    ) -> None:
        target = self._mt5_research_history_snapshot_path()
        target.parent.mkdir(parents=True, exist_ok=True)
        payload = asdict(history)
        payload["candles_by_market"] = self._mt5_research_history_candles_payload(
            list(getattr(history, "pairs", []) or [])
        )
        target.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        self._save_mt5_research_history_database(payload)

    def _save_mt5_research_history_database(self, payload: dict[str, Any]) -> None:
        database_path = self.mt5_research_history_database_path()
        database_path.parent.mkdir(parents=True, exist_ok=True)
        updated_at = str(
            payload.get("last_update") or datetime.now(timezone.utc).isoformat()
        )
        pairs = [
            item
            for item in payload.get("pairs", []) or []
            if isinstance(item, dict)
        ]
        candles_by_market = payload.get("candles_by_market", {})
        if not isinstance(candles_by_market, dict):
            candles_by_market = {}

        with sqlite3.connect(database_path) as connection:
            connection.execute("PRAGMA journal_mode=WAL")
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS mt5_history_metadata (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS mt5_history_pairs (
                    pair TEXT NOT NULL,
                    timeframe TEXT NOT NULL,
                    status TEXT NOT NULL,
                    decision TEXT NOT NULL,
                    last_price REAL,
                    received_candles INTEGER NOT NULL,
                    last_candle_time TEXT,
                    last_update TEXT,
                    payload_json TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    PRIMARY KEY (pair, timeframe)
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS mt5_history_candles (
                    pair TEXT NOT NULL,
                    timeframe TEXT NOT NULL,
                    candle_time TEXT NOT NULL,
                    open REAL NOT NULL,
                    high REAL NOT NULL,
                    low REAL NOT NULL,
                    close REAL NOT NULL,
                    volume INTEGER NOT NULL,
                    payload_json TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    PRIMARY KEY (pair, timeframe, candle_time)
                )
                """
            )
            connection.execute("DELETE FROM mt5_history_metadata")
            connection.execute("DELETE FROM mt5_history_pairs")
            connection.execute("DELETE FROM mt5_history_candles")
            metadata = {
                "connection_status": payload.get("connection_status", "N/D"),
                "server": payload.get("server", "N/D"),
                "account": payload.get("account", "N/D"),
                "timeframe": payload.get("timeframe", "N/D"),
                "last_update": payload.get("last_update", "N/D"),
                "snapshot_path": str(
                    self._mt5_research_history_snapshot_path().resolve()
                ),
            }
            for key, value in metadata.items():
                connection.execute(
                    """
                    INSERT INTO mt5_history_metadata (key, value, updated_at)
                    VALUES (?, ?, ?)
                    """,
                    (key, str(value), updated_at),
                )
            for row in pairs:
                pair = str(row.get("pair", "") or "").upper()
                timeframe = str(row.get("timeframe", "") or "").upper()
                if not pair or not timeframe:
                    continue
                connection.execute(
                    """
                    INSERT INTO mt5_history_pairs (
                        pair, timeframe, status, decision, last_price,
                        received_candles, last_candle_time, last_update,
                        payload_json, updated_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        pair,
                        timeframe,
                        str(row.get("status", "N/D")),
                        str(row.get("decision", "WAIT")),
                        self._optional_float(row.get("last_price")),
                        int(row.get("received_candles", 0) or 0),
                        str(row.get("last_candle_time", "") or ""),
                        str(row.get("last_update", "") or ""),
                        json.dumps(row, ensure_ascii=False),
                        updated_at,
                    ),
                )
            for key, candles in candles_by_market.items():
                if (
                    not isinstance(key, str)
                    or "|" not in key
                    or not isinstance(candles, list)
                ):
                    continue
                pair, timeframe = [part.upper() for part in key.split("|", 1)]
                for candle in candles:
                    if not isinstance(candle, dict):
                        continue
                    candle_time = str(candle.get("data", "") or "")
                    if not candle_time:
                        continue
                    connection.execute(
                        """
                        INSERT INTO mt5_history_candles (
                            pair, timeframe, candle_time, open, high, low,
                            close, volume, payload_json, updated_at
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            pair,
                            timeframe,
                            candle_time,
                            float(candle.get("abertura", 0.0) or 0.0),
                            float(candle.get("maxima", 0.0) or 0.0),
                            float(candle.get("minima", 0.0) or 0.0),
                            float(candle.get("fechamento", 0.0) or 0.0),
                            int(candle.get("volume", 0) or 0),
                            json.dumps(candle, ensure_ascii=False),
                            updated_at,
                        ),
                    )
            connection.commit()

    def _load_mt5_research_history_snapshot(
        self,
    ) -> MT5ForexSignalDashboard | None:
        target = self._mt5_research_history_snapshot_path()
        if not target.exists():
            return None
        try:
            payload = json.loads(target.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return None
        rows = [
            MT5ForexSignalRow(**row)
            for row in list(payload.get("pairs", []) or [])
            if isinstance(row, dict)
        ]
        self._restore_mt5_research_history_candles(
            payload.get("candles_by_market", {})
        )
        data = {
            key: value
            for key, value in payload.items()
            if key not in {"pairs", "connection_diagnostic", "candles_by_market"}
        }
        diagnostic_payload = payload.get("connection_diagnostic")
        if isinstance(diagnostic_payload, dict):
            data["connection_diagnostic"] = MT5ConnectionDiagnostic(
                **{
                    key: value
                    for key, value in diagnostic_payload.items()
                    if key != "steps"
                }
            )
        return MT5ForexSignalDashboard(pairs=rows, **data)

    def _mt5_research_history_candles_payload(
        self,
        rows: list[MT5ForexSignalRow],
    ) -> dict[str, list[dict[str, object]]]:
        payload: dict[str, list[dict[str, object]]] = {}
        for row in rows:
            pair = str(getattr(row, "pair", "") or "").upper()
            timeframe = str(getattr(row, "timeframe", "") or "").upper()
            if not pair or not timeframe:
                continue
            candles = self._latest_mt5_forex_candles(pair, timeframe)
            if not candles:
                continue
            payload[f"{pair}|{timeframe}"] = [asdict(candle) for candle in candles]
        return payload

    def _restore_mt5_research_history_candles(
        self,
        payload: object,
    ) -> None:
        if not isinstance(payload, dict):
            return
        for key, items in payload.items():
            if not isinstance(key, str) or "|" not in key or not isinstance(items, list):
                continue
            pair, timeframe = key.split("|", 1)
            candles = [
                Candle(
                    data=str(item.get("data", "")),
                    abertura=float(item.get("abertura", 0.0) or 0.0),
                    maxima=float(item.get("maxima", 0.0) or 0.0),
                    minima=float(item.get("minima", 0.0) or 0.0),
                    fechamento=float(item.get("fechamento", 0.0) or 0.0),
                    volume=int(item.get("volume", 0) or 0),
                )
                for item in items
                if isinstance(item, dict)
            ]
            if candles:
                self.mt5_market_data_service.latest_forex_candles[
                    (pair.upper(), timeframe.upper())
                ] = candles

    def _combined_mt5_connection_status(
        self,
        snapshots: list[MT5ForexSignalDashboard],
    ) -> str:
        if any(str(getattr(snapshot, "connection_status", "")).upper() == "CONNECTED" for snapshot in snapshots):
            return "CONNECTED"
        return "DISCONNECTED"

    def _first_non_empty_attr(
        self,
        snapshots: list[MT5ForexSignalDashboard],
        name: str,
        default: str,
    ) -> str:
        for snapshot in snapshots:
            value = str(getattr(snapshot, name, "") or "")
            if value and value != "N/D":
                return value
        return default

    def _latest_mt5_history_price(self, rows: list[MT5ForexSignalRow]) -> float | None:
        for row in reversed(rows):
            price = getattr(row, "last_price", None)
            if price is not None:
                return float(price)
        return None

    def _mt5_research_history_has_candle_cache(
        self,
        history: MT5ForexSignalDashboard,
    ) -> bool:
        rows = list(getattr(history, "pairs", []) or [])
        if not rows:
            return False
        return all(
            bool(
                self._latest_mt5_forex_candles(
                    str(getattr(row, "pair", "") or ""),
                    str(getattr(row, "timeframe", "") or ""),
                )
            )
            for row in rows
            if str(getattr(row, "pair", "") or "")
            and str(getattr(row, "timeframe", "") or "")
        )

    def _mt5_research_history_has_usable_rows(
        self,
        history: MT5ForexSignalDashboard,
    ) -> bool:
        """Permite recalcular pelo resumo multi-TF salvo mesmo sem candles brutos."""
        return any(
            str(getattr(row, "status", "") or "").upper() == "OK"
            and int(getattr(row, "received_candles", 0) or 0) > 0
            for row in list(getattr(history, "pairs", []) or [])
        )

    def _should_preload_mt5_research_snapshot(self) -> bool:
        """Evita travar a abertura carregando snapshot historico grande."""
        target = self._mt5_research_snapshot_path()
        if not target.exists():
            return False
        try:
            max_bytes = int(
                os.getenv("TRADERIA_MT5_RESEARCH_PRELOAD_MAX_BYTES", "5242880")
            )
            return target.stat().st_size <= max_bytes
        except (OSError, ValueError):
            return False

    def _save_mt5_research_snapshot(
        self,
        research: DashboardMT5HeuristicResearchViewModel,
    ) -> None:
        object.__setattr__(self, "mt5_research_snapshot_cache", research)
        target = self._mt5_research_snapshot_path()
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            json.dumps(asdict(research), ensure_ascii=False, separators=(",", ":")),
            encoding="utf-8",
        )
        self._save_mt5_research_runtime_index(research)

    def _save_mt5_research_experimental_snapshot(
        self,
        research: DashboardMT5HeuristicResearchViewModel,
        label: str,
    ) -> None:
        target = self._mt5_research_experimental_snapshot_path(label)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            json.dumps(asdict(research), ensure_ascii=False, separators=(",", ":")),
            encoding="utf-8",
        )

    def _mt5_research_experimental_rr_snapshot(
        self,
        research: DashboardMT5HeuristicResearchViewModel,
        target_rr: float,
    ) -> DashboardMT5HeuristicResearchViewModel:
        scenarios = [
            scenario
            for scenario in list(getattr(research, "scenario_ranking", []) or [])
            if self._mt5_scenario_rr_matches(scenario, target_rr)
        ]
        scenarios = sorted(
            scenarios,
            key=lambda scenario: (
                -float(getattr(scenario, "score", 0.0) or 0.0),
                str(getattr(scenario, "pair", "")),
                str(getattr(scenario, "timeframe", "")),
                str(getattr(scenario, "model", "")),
            ),
        )
        best_scenarios = self._best_mt5_scenarios_by_pair(scenarios)
        best_scenario = max(
            best_scenarios,
            key=self._mt5_lab_target_rank,
            default=None,
        )
        if best_scenario is None:
            return replace(
                research,
                rows=[],
                scenario_ranking=scenarios,
                best_scenarios_by_market=[],
                best_scenario=None,
                best_pair="NONE",
                best_heuristic="NONE",
                best_score=0.0,
                best_decision="WAIT",
                best_confidence=0.0,
                winner_configuration={"rr": f"{target_rr:.1f}"},
                winner_score_breakdown={},
                winner_research_configuration={
                    "Modo": "RR3_EXPERIMENTAL",
                    "Operacional": "NAO",
                },
                status="RR3_EXPERIMENTAL_SEM_CENARIO",
                message=(
                    "Snapshot experimental RR3 gerado sem cenarios RR3 "
                    "aproveitaveis no ranking."
                ),
                source="MT5_RESEARCH_RR3_EXPERIMENTAL",
            )
        parameters = dict(getattr(best_scenario, "parameters", {}) or {})
        winner_configuration = {
            "alpha": str(getattr(best_scenario, "alpha_id", "N/D")),
            "pair": str(getattr(best_scenario, "pair", "N/D")),
            "timeframe": str(getattr(best_scenario, "timeframe", "N/D")),
            "model": str(getattr(best_scenario, "model", "N/D")),
            "decision": str(getattr(best_scenario, "decision", "WAIT")),
            **{str(key): str(value) for key, value in parameters.items()},
            "rr": f"{target_rr:.1f}",
        }
        return replace(
            research,
            scenario_ranking=scenarios,
            best_scenarios_by_market=best_scenarios,
            best_scenario=best_scenario,
            best_pair=str(getattr(best_scenario, "pair", "NONE")),
            best_heuristic=str(getattr(best_scenario, "model", "NONE")),
            best_score=float(getattr(best_scenario, "score", 0.0) or 0.0),
            best_decision=str(getattr(best_scenario, "decision", "WAIT")),
            best_confidence=float(
                getattr(best_scenario, "lab_confidence", 0.0) or 0.0
            ),
            winner_configuration=winner_configuration,
            winner_score_breakdown={
                "Modo": "RR3_EXPERIMENTAL",
                "RR": f"{target_rr:.1f}",
                "Cenarios RR3": str(len(scenarios)),
                "Pares vencedores RR3": str(len(best_scenarios)),
            },
            winner_research_configuration={
                "Modo": "RR3_EXPERIMENTAL",
                "Operacional": "M3",
                "Snapshot operacional preservado": str(
                    self._mt5_research_snapshot_path()
                ),
                "Snapshot experimental": str(
                    self._mt5_research_experimental_snapshot_path("rr3")
                ),
            },
            status="RR3_EXPERIMENTAL",
            message=(
                "Snapshot experimental RR3 gerado em arquivo separado. "
                "Alimenta o fluxo M3 quando o modelo operacional M3 estiver ativo."
            ),
            source="MT5_RESEARCH_RR3_EXPERIMENTAL",
        )

    def _mt5_scenario_rr_matches(
        self,
        scenario: DashboardMT5ScenarioViewModel,
        target_rr: float,
    ) -> bool:
        parameters = dict(getattr(scenario, "parameters", {}) or {})
        try:
            scenario_rr = float(parameters.get("rr", "nan"))
        except (TypeError, ValueError):
            return False
        return math.isclose(scenario_rr, float(target_rr), rel_tol=1e-9, abs_tol=1e-9)

    @staticmethod
    def _mt5_research_only_parameters(
        parameters: dict[str, object] | None,
    ) -> bool:
        """Interpreta o guardrail RESEARCH_ONLY inclusive em snapshots JSON."""
        value = (parameters or {}).get("research_only", False)
        if isinstance(value, str):
            return value.strip().lower() in {
                "1",
                "true",
                "yes",
                "on",
                "sim",
                "s",
            }
        return bool(value)

    def _load_mt5_research_snapshot(
        self,
    ) -> DashboardMT5HeuristicResearchViewModel | None:
        if (
            self.mt5_research_snapshot_cache is not None
            and str(getattr(self.mt5_research_snapshot_cache, "source", ""))
            != "MT5_RESEARCH_SNAPSHOT_ROWS"
            and str(getattr(self.mt5_research_snapshot_cache, "status", ""))
            != "SNAPSHOT_ROWS_ONLY"
        ):
            return self.mt5_research_snapshot_cache
        target = self._mt5_research_snapshot_path()
        if not target.exists():
            return None
        try:
            payload = json.loads(target.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return None
        rows = [
            self._view_model_from_payload(DashboardMT5HeuristicResearchRowViewModel, row)
            for row in list(payload.get("rows", []) or [])
            if isinstance(row, dict)
        ]
        scenario_ranking = [
            self._view_model_from_payload(DashboardMT5ScenarioViewModel, row)
            for row in list(payload.get("scenario_ranking", []) or [])
            if isinstance(row, dict)
        ]
        best_scenarios_by_market = [
            self._view_model_from_payload(DashboardMT5ScenarioViewModel, row)
            for row in list(payload.get("best_scenarios_by_market", []) or [])
            if isinstance(row, dict)
        ]
        best_scenario_payload = payload.get("best_scenario")
        best_scenario = (
            self._view_model_from_payload(
                DashboardMT5ScenarioViewModel,
                best_scenario_payload,
            )
            if isinstance(best_scenario_payload, dict)
            else None
        )
        if self._is_legacy_mt5_research_snapshot(scenario_ranking):
            return None
        fields = {
            "best_pair",
            "best_heuristic",
            "best_score",
            "best_decision",
            "best_confidence",
            "winner_configuration",
            "winner_score_breakdown",
            "winner_diagnostics",
            "winner_research_configuration",
            "status",
            "message",
            "is_research_only",
            "last_update",
            "candles_loaded",
            "timeframe",
            "source",
        }
        data = {key: payload[key] for key in fields if key in payload}
        snapshot = DashboardMT5HeuristicResearchViewModel(
            rows=rows,
            scenario_ranking=scenario_ranking,
            best_scenarios_by_market=best_scenarios_by_market,
            best_scenario=best_scenario,
            **data,
        )
        snapshot = self._normalize_mt5_research_snapshot(snapshot)
        object.__setattr__(self, "mt5_research_snapshot_cache", snapshot)
        return snapshot

    def _view_model_from_payload(
        self,
        model_type: type,
        payload: dict[str, object],
    ) -> object:
        allowed_fields = {item.name for item in dataclass_fields(model_type)}
        return model_type(
            **{
                key: value
                for key, value in dict(payload).items()
                if key in allowed_fields
            }
        )

    def _mt5_research_rows_snapshot(
        self,
    ) -> DashboardMT5HeuristicResearchViewModel | None:
        """Carrega somente rows do snapshot grande do Research Lab."""
        indexed = self._load_mt5_research_runtime_index()
        if indexed is not None:
            return indexed
        if (
            self.mt5_research_snapshot_cache is not None
            and list(getattr(self.mt5_research_snapshot_cache, "rows", []) or [])
            and str(getattr(self.mt5_research_snapshot_cache, "source", ""))
            != "MT5_RESEARCH_SNAPSHOT_ROWS"
            and str(getattr(self.mt5_research_snapshot_cache, "status", ""))
            != "SNAPSHOT_ROWS_ONLY"
        ):
            return self.mt5_research_snapshot_cache
        target = self._mt5_research_snapshot_path()
        if not target.exists():
            return None
        try:
            max_bytes = int(
                os.getenv("TRADERIA_MT5_RESEARCH_ROWS_FALLBACK_MAX_BYTES", "5242880")
            )
            if target.stat().st_size > max_bytes:
                return None
        except (OSError, ValueError):
            return None
        try:
            rows_payload = self._read_json_top_level_array(target, "rows")
        except (OSError, ValueError, json.JSONDecodeError):
            return None
        rows = [
            DashboardMT5HeuristicResearchRowViewModel(**row)
            for row in rows_payload
            if isinstance(row, dict)
        ]
        if not rows:
            return None
        research = DashboardMT5HeuristicResearchViewModel(
            rows=rows,
            status="SNAPSHOT_ROWS_ONLY",
            source="MT5_RESEARCH_SNAPSHOT_ROWS",
            message="Constantes do Lab carregadas de forma leve pelo bloco rows.",
        )
        return research

    def _save_mt5_research_runtime_index(
        self,
        research: DashboardMT5HeuristicResearchViewModel,
    ) -> None:
        """Persiste indice pequeno usado pelo ciclo Forex leve."""
        target = self._mt5_research_runtime_index_path()
        target.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "status": getattr(research, "status", "N/D"),
            "source": getattr(research, "source", "MT5_RESEARCH_SNAPSHOT"),
            "message": getattr(research, "message", "Indice leve do Research Lab."),
            "last_update": getattr(research, "last_update", "N/D"),
            "candles_loaded": getattr(research, "candles_loaded", 0),
            "timeframe": getattr(research, "timeframe", "M1"),
            "rows": [
                asdict(row) if hasattr(row, "__dataclass_fields__") else dict(row)
                for row in list(getattr(research, "rows", []) or [])
            ],
            "best_scenarios_by_market": [
                asdict(scenario)
                if hasattr(scenario, "__dataclass_fields__")
                else dict(scenario)
                for scenario in list(
                    getattr(research, "best_scenarios_by_market", []) or []
                )
            ],
            "best_scenario": (
                asdict(getattr(research, "best_scenario"))
                if getattr(research, "best_scenario", None) is not None
                else None
            ),
        }
        target.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def _load_mt5_research_runtime_index(
        self,
    ) -> DashboardMT5HeuristicResearchViewModel | None:
        """Carrega indice pequeno de rows sem tocar no snapshot completo."""
        target = self._mt5_research_runtime_index_path()
        if not target.exists():
            return None
        try:
            payload = json.loads(target.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return None
        rows = [
            self._view_model_from_payload(DashboardMT5HeuristicResearchRowViewModel, row)
            for row in list(payload.get("rows", []) or [])
            if isinstance(row, dict)
        ]
        if not rows:
            return None
        best_scenarios = [
            self._view_model_from_payload(DashboardMT5ScenarioViewModel, row)
            for row in list(payload.get("best_scenarios_by_market", []) or [])
            if isinstance(row, dict)
        ]
        best_scenario_payload = payload.get("best_scenario")
        best_scenario = (
            self._view_model_from_payload(
                DashboardMT5ScenarioViewModel,
                best_scenario_payload,
            )
            if isinstance(best_scenario_payload, dict)
            else None
        )
        return DashboardMT5HeuristicResearchViewModel(
            rows=rows,
            best_scenarios_by_market=best_scenarios,
            best_scenario=best_scenario,
            status="SNAPSHOT_ROWS_ONLY",
            source="MT5_RESEARCH_RUNTIME_INDEX",
            message=str(
                payload.get("message")
                or "Constantes do Lab carregadas pelo indice leve runtime."
            ),
            last_update=str(payload.get("last_update") or "N/D"),
            candles_loaded=int(payload.get("candles_loaded") or 0),
            timeframe=str(payload.get("timeframe") or "M1"),
        )

    def _read_json_top_level_array(self, path: Path, key: str) -> list[object]:
        """Le um array top-level sem carregar o JSON inteiro em memoria."""
        marker = f'"{key}"'
        buffer = path.read_text(encoding="utf-8")
        marker_index = buffer.index(marker)
        colon_index = buffer.index(":", marker_index)
        array_start = buffer.index("[", colon_index)
        depth = 0
        in_string = False
        escaped = False
        for index in range(array_start, len(buffer)):
            char = buffer[index]
            if in_string:
                if escaped:
                    escaped = False
                elif char == "\\":
                    escaped = True
                elif char == '"':
                    in_string = False
            else:
                if char == '"':
                    in_string = True
                elif char == "[":
                    depth += 1
                elif char == "]":
                    depth -= 1
                    if depth == 0:
                        parsed = json.loads(buffer[array_start : index + 1])
                        if not isinstance(parsed, list):
                            raise ValueError(f"Campo {key} nao e lista.")
                        return parsed
        raise ValueError(f"Array {key} incompleto.")

    def _normalize_mt5_research_snapshot(
        self,
        snapshot: DashboardMT5HeuristicResearchViewModel,
    ) -> DashboardMT5HeuristicResearchViewModel:
        """Reconstroi campos derivados para snapshots salvos antes do contrato atual."""
        scenarios = list(getattr(snapshot, "scenario_ranking", []) or [])
        if not scenarios:
            return snapshot
        best_scenarios = self._best_mt5_scenarios_by_pair(scenarios)
        if not best_scenarios:
            return replace(
                snapshot,
                best_scenarios_by_market=[],
                best_scenario=None,
                best_pair="NONE",
                best_heuristic="WAIT_NO_EDGE",
                best_score=0.0,
                best_decision="WAIT",
                best_confidence=0.0,
                winner_research_configuration={},
            )
        best = max(best_scenarios, key=self._mt5_lab_target_rank)
        winner_configuration = self._mt5_research_configuration_with_scenario_evidence(
            dict(getattr(snapshot, "winner_research_configuration", {}) or {}),
            best,
        )
        return replace(
            snapshot,
            best_scenarios_by_market=best_scenarios,
            best_scenario=best,
            best_pair=best.pair,
            best_heuristic=best.model,
            best_score=best.score,
            best_decision=best.decision,
            best_confidence=best.lab_confidence,
            winner_research_configuration=winner_configuration,
        )

    def _is_legacy_mt5_research_snapshot(
        self,
        scenarios: list[DashboardMT5ScenarioViewModel],
    ) -> bool:
        return any(
            float(getattr(scenario, "lab_confidence", 0.0) or 0.0) > 0.0
            and int(getattr(scenario, "lab_confidence_sample_size", 0) or 0) == 0
            and str(
                getattr(
                    scenario,
                    "lab_confidence_source",
                    "SCENARIO_HISTORICAL_EVIDENCE",
                )
            )
            == "SCENARIO_HISTORICAL_EVIDENCE"
            for scenario in scenarios
        )

    def export_mt5_visual_signals(
        self,
        output_path: object | None = None,
    ) -> MT5VisualSignalExportResult:
        """Exporta sinais visuais read-only para indicador MT5."""
        target = self._mt5_visual_signals_output_path(output_path)
        view_model = self.get_dashboard_view_model()
        result = self.mt5_visual_signal_exporter.export(
            view_model.mt5_forex_signals,
            target,
        )
        if output_path is None:
            self._apply_mt5_demo_stop_management(target)
        return result

    def _apply_mt5_demo_stop_management(self, visual_path: Path) -> None:
        """Aciona Position Manager sem alterar score, Lab ou entrada."""
        if not self._mt5_demo_execution_enabled():
            return
        self._enable_mt5_demo_provider()
        try:
            payload = json.loads(visual_path.read_text(encoding="utf-8"))
            signals = payload.get("signals", [])
            if isinstance(signals, list):
                manager = PositionManagerService(
                    provider=self.demo_robot_execution_service,
                    assisted_execution_enabled=(
                        self._dynamic_exit_demo_sl_assisted_enabled()
                    ),
                )
                Model23BasketManager(
                    execution_service=self.demo_robot_execution_service,
                ).evaluate_once()
                plans = self._position_manager_plans_from_open_execution_records()
                if plans:
                    manager.manage_plans(plans)
                else:
                    manager.manage_signals(signals)
        except (OSError, ValueError, RuntimeError, TypeError):
            return

    def manage_mt5_open_execution_positions(self) -> list:
        """Manage recorded open tickets without regenerating entries or visual files."""
        if not self._mt5_demo_execution_enabled():
            return []
        self._enable_mt5_demo_provider()
        plans = self._position_manager_plans_from_open_execution_records()
        if not plans:
            return []
        manager = PositionManagerService(
            provider=self.demo_robot_execution_service,
            assisted_execution_enabled=self._dynamic_exit_demo_sl_assisted_enabled(),
        )
        return manager.manage_plans(plans)

    def _position_manager_plans_from_open_execution_records(
        self,
    ) -> list[PositionTradePlan]:
        """Usa o plano original de cada ordem aberta para gerir cada ticket."""
        list_positions = getattr(self.demo_robot_execution_service, "list_open_positions", None)
        if not callable(list_positions):
            return []
        open_positions = list(list_positions() or [])
        open_tickets = {
            int(getattr(position, "ticket", 0) or 0)
            for position in open_positions
            if int(getattr(position, "ticket", 0) or 0) > 0
        }
        if not open_tickets:
            return []
        plans: list[PositionTradePlan] = []
        seen: set[int] = set()
        for record in self._iter_mt5_demo_execution_jsonl_reverse():
            if not bool(record.get("accepted")):
                continue
            ticket = self._int_or_none(record.get("ticket"))
            if ticket is None or ticket not in open_tickets or ticket in seen:
                continue
            plan = PositionTradePlan.from_signal(
                self._position_manager_signal_from_execution_record(record)
            )
            if plan is not None:
                plans.append(plan)
                seen.add(ticket)
                if seen == open_tickets:
                    break
        return plans

    def _position_manager_signal_from_execution_record(
        self,
        record: dict[str, Any],
    ) -> dict[str, Any]:
        snapshot = dict(record.get("plan_snapshot") or {})
        parameters = dict(snapshot.get("stop_management_parameters") or {})
        recorded_model = str(
            record.get("operational_model")
            or snapshot.get("operational_model")
            or ""
        ).upper()
        basket_source_model = str(
            parameters.get("source_operational_model") or ""
        ).upper()
        effective_model = (
            basket_source_model
            if (is_model23(recorded_model) or is_model29(recorded_model) or is_model24(recorded_model) or is_model30(recorded_model))
            and basket_source_model
            and not (is_model29(recorded_model) and parameters.get("m29_mirrored"))
            else recorded_model
        )
        recorded_management = (
            record.get("exit_policy")
            or record.get("exit_setup")
            or snapshot.get("stop_management")
            or snapshot.get("exit_model")
        )
        effective_management = (
            parameters.get("source_stop_management") or recorded_management
            if is_model23(recorded_model) or is_model29(recorded_model) or is_model24(recorded_model)
            else recorded_management
        )
        indicators = {
            "atr": snapshot.get("atr"),
            "momentum": snapshot.get("momentum"),
            "volatility": snapshot.get("volatility"),
            "spread": snapshot.get("spread"),
            "support": snapshot.get("support"),
            "resistance": snapshot.get("resistance"),
            "swing_high": snapshot.get("swing_high"),
            "swing_low": snapshot.get("swing_low"),
        }
        return {
            "ticket": record.get("ticket"),
            "symbol": record.get("symbol") or snapshot.get("symbol"),
            "decision": record.get("side") or snapshot.get("direction"),
            "entry": record.get("entry_price") or snapshot.get("entry_price"),
            "stop": record.get("stop") or snapshot.get("initial_stop"),
            "target": record.get("target") or snapshot.get("target"),
            "risk_reward": record.get("risk_reward") or snapshot.get("risk_reward"),
            "stop_management": effective_management,
            "stop_management_parameters": parameters,
            "alpha_id": record.get("alpha_id") or snapshot.get("alpha_id"),
            "alpha_version": record.get("alpha_version") or snapshot.get("alpha_version"),
            "beta_id": (
                parameters.get("source_beta_id")
                or record.get("beta_id")
                or snapshot.get("beta_id")
            ),
            "beta_version": (
                parameters.get("source_beta_version")
                or record.get("beta_version")
                or snapshot.get("beta_version")
            ),
            "beta_mode": (
                parameters.get("source_beta_mode")
                or record.get("beta_mode")
                or snapshot.get("beta_mode")
            ),
            "timeframe": snapshot.get("timeframe") or record.get("timeframe"),
            "last_candle_time": snapshot.get("candle_time"),
            "plan_status": snapshot.get("status") or "PLANO_VALIDO",
            "lab_configuration_source": snapshot.get("source") or "EXECUTION_RECORD",
            "operational_model": effective_model,
            "entry_setup": (
                record.get("entry_setup")
                or snapshot.get("entry_setup")
                or snapshot.get("active_model")
            ),
            "market_indicators": {
                key: value for key, value in indicators.items() if value is not None
            },
        }

    def _mt5_visual_signals_output_path(self, output_path: object | None) -> Path:
        if output_path is not None:
            return Path(output_path)
        configured = os.getenv("TRADERIA_MT5_VISUAL_SIGNALS_PATH", "").strip()
        if configured:
            return Path(configured)
        detected = self._detect_mt5_visual_signals_path()
        if detected is not None:
            return detected
        return Path(".traderia") / "traderia_signals.json"

    def recalculate_mt5_research(
        self,
        timeframe: str = "M1",
    ) -> MT5ForexSignalDashboard:
        """Compatibilidade: executa calibracao MT5 sob demanda."""
        self.run_mt5_research_calibration(timeframe=timeframe)
        data = self.get_mt5_forex_signals()
        self._auto_export_mt5_visual_signals()
        return data

    def _auto_export_mt5_visual_signals(self) -> MT5VisualSignalExportResult | None:
        """Sincroniza o JSON visual automaticamente sem impactar o fluxo MT5."""
        min_interval = self._positive_float(
            os.getenv("TRADERIA_MT5_VISUAL_AUTO_EXPORT_MIN_INTERVAL_SECONDS", "5"),
            5.0,
        )
        now = time.monotonic()
        if (
            min_interval > 0.0
            and self.mt5_visual_auto_export_last_run > 0.0
            and now - self.mt5_visual_auto_export_last_run < min_interval
        ):
            return None
        if os.getenv("TRADERIA_MT5_VISUAL_SIGNALS_ENABLED", "1").strip() != "1":
            try:
                target = self._mt5_visual_signals_output_path(None)
                self.mt5_visual_signal_exporter.clear(target)
                object.__setattr__(self, "mt5_visual_auto_export_last_run", now)
                return None
            except (OSError, ValueError, RuntimeError):
                return None
        try:
            target = self._mt5_visual_signals_output_path(None)
            forex_view_model = self.get_mt5_forex_runtime_view_model()
            result = self.mt5_visual_signal_exporter.export(
                forex_view_model,
                target,
            )
            self._apply_mt5_demo_stop_management(target)
            object.__setattr__(self, "mt5_visual_auto_export_last_run", now)
            return result
        except (OSError, ValueError, RuntimeError):
            return None

    def _append_demo_robot_visual_signal(
        self,
        robot: DashboardDemoRobotViewModel,
    ) -> None:
        """Registra a ultima ordem demo no historico visual consumido pelo MT5."""
        if robot.entry_price is None or robot.decision not in {"BUY", "SELL"}:
            return

        target = self._mt5_visual_signals_output_path(None)
        try:
            payload = json.loads(target.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            payload = {
                "schema_version": "traderia.mt5.visual_signals.v1",
                "generated_at": datetime.now(timezone.utc).isoformat(),
                "source": "TraderIA",
                "mode": "VISUAL_ONLY",
                "read_only": True,
                "order_execution": "NOT_ALLOWED_BY_INDICATOR",
                "signals": [],
                "signal_history": [],
            }

        signal = {
            "symbol": robot.selected_pair,
            "timeframe": robot.timeframe,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "last_candle_time": datetime.now(timezone.utc).isoformat(),
            "decision": robot.decision,
            "entry": robot.entry_price,
            "stop": robot.stop,
            "target": robot.target,
            "rr": self._visual_risk_reward(robot),
            "model": robot.model,
            "score": 0.0,
            "confidence": 0.0,
            "lab_alpha_id": str(
                dict(robot.lab_configuration).get("alpha", "ALPHA001")
            ),
            "alpha_id": str(dict(robot.lab_configuration).get("alpha", "ALPHA001")),
            "alpha_version": str(
                dict(robot.lab_configuration).get("alpha_version", "v1")
            ),
            "beta_id": str(
                dict(robot.lab_configuration).get("beta_id", "BETA001")
            ),
            "beta_version": str(
                dict(robot.lab_configuration).get("beta_version", "BETA v1")
            ),
            "beta_mode": str(
                dict(robot.lab_configuration).get("beta_mode", "PROTECT_ONLY")
            ),
            "lab_timeframe": str(
                dict(robot.lab_configuration).get("timeframe", robot.timeframe)
            ),
            "lab_configuration_source": str(
                dict(robot.lab_configuration).get("source", "RESEARCH_LAB")
            ),
            "lab_configuration": dict(robot.lab_configuration),
            "market_indicators": dict(robot.market_indicators),
            "active_indicators": list(robot.active_indicators),
            "plan_status": "PLANO_VALIDO",
            "reason": robot.result_message or robot.message,
            "reason_codes": [robot.status, robot.result_status],
            "theoretical_entry_status": "ORDEM_DEMO",
            "theoretical_entry_direction": robot.decision,
            "trigger_candle": datetime.now(timezone.utc).isoformat(),
            "exit_model": "MT5_DEMO_EXECUTION",
            "robot_status": (
                "ORDEM_ENVIADA_DEMO"
                if robot.result_status == "ACCEPTED"
                else robot.status
            ),
            "visual_only": True,
        }

        history = payload.get("signal_history", [])
        if not isinstance(history, list):
            history = []
        history.append(signal)
        payload["signal_history"] = history[
            -self.mt5_visual_signal_exporter.MAX_HISTORY_SIGNALS :
        ]
        payload["generated_at"] = datetime.now(timezone.utc).isoformat()
        payload["read_only"] = True
        payload["order_execution"] = "NOT_ALLOWED_BY_INDICATOR"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            json.dumps(payload, ensure_ascii=True, indent=2) + "\n",
            encoding="utf-8",
        )

    def _visual_risk_reward(self, robot: DashboardDemoRobotViewModel) -> float:
        if robot.stop is None or robot.target is None or robot.entry_price is None:
            return 0.0
        risk = abs(robot.entry_price - robot.stop)
        reward = abs(robot.target - robot.entry_price)
        if risk <= 0.0:
            return 0.0
        return reward / risk

    def _detect_mt5_visual_signals_path(self) -> Path | None:
        return self.mt5_visual_signal_path_resolver.detect()

    def test_mt5_connection(
        self,
        symbol: str = "EURUSD",
        timeframe: str = "H1",
    ) -> MT5ConnectionDiagnostic:
        """Executa diagnostico MT5 read-only pela fachada do dashboard."""
        return self.mt5_market_data_service.diagnose_mt5_connection(
            symbol=symbol,
            timeframe=timeframe,
        )

    def prepare_demo_execution_order(
        self,
        strategy_signal: StrategySignal,
        market_snapshot: MarketSnapshot,
        risk_decision: RiskDecision,
        entry_price: float,
        stop_points: float,
        target_points: float,
    ) -> tuple[DecisionContext, ExecutionOrder | None]:
        """Prepara ordem demo sem enviar ao provider externo."""
        return self.demo_execution_service.prepare_order(
            strategy_signal=strategy_signal,
            market_snapshot=market_snapshot,
            risk_decision=risk_decision,
            entry_price=entry_price,
            stop_points=stop_points,
            target_points=target_points,
        )

    def submit_demo_execution_order(
        self,
        decision_context: DecisionContext,
        order: ExecutionOrder | None,
        paper_validated: bool,
    ) -> ExecutionResult:
        """Submete ordem demo pelo fluxo separado de execucao."""
        return self.demo_execution_service.submit_demo_order(
            decision_context=decision_context,
            order=order,
            paper_validated=paper_validated,
        )

    def list_demo_execution_audit_log(self) -> list[DemoExecutionAuditRecord]:
        """Lista tentativas de execucao demo registradas pela fachada."""
        return self.demo_execution_service.list_audit_log()

    def execute_dynamic_exit_demo_sl_assisted(
        self,
        *,
        symbol: str,
        ticket: int,
        side: str,
        current_stop: float,
        approved_stop: float,
        current_price: float,
        candle_key: str = "N/D",
        user_confirmed: bool = False,
    ) -> DynamicExitDemoSLExecutionResult:
        """Executa clique assistido para mover somente SL em conta demo."""
        if self._mt5_demo_execution_enabled():
            self._enable_mt5_demo_provider()
        provider = getattr(self.demo_robot_execution_service, "provider", None)
        if not hasattr(provider, "modify_demo_position_stop_loss"):
            provider = None
        decision = DynamicExitSimulationDecision(
            symbol=symbol,
            ticket=int(ticket),
            side=side,
            current_stop=float(current_stop),
            approved_stop=float(approved_stop),
            allowed_to_simulate=True,
            candle_key=candle_key,
        )
        return self.dynamic_exit_demo_sl_execution_service.execute_assisted(
            decision=decision,
            executor=provider,
            enabled=self._dynamic_exit_demo_sl_assisted_enabled(),
            user_confirmed=user_confirmed,
            robot_armed=bool(self.mt5_demo_robot_service.enabled),
            demo_account_confirmed=self._mt5_demo_execution_enabled(),
            current_price=float(current_price),
        )

    def list_dynamic_exit_demo_sl_audit_log(
        self,
    ) -> list[DynamicExitDemoSLExecutionResult]:
        """Lista auditoria da execucao assistida de SL dinamico demo."""
        return self.dynamic_exit_demo_sl_execution_service.list_audit_log()

    def get_mt5_trade_audit_report(self) -> DashboardMT5TradeAuditViewModel:
        """Retorna auditoria MT5 sem expor a UI a chamadas nativas bloqueantes."""
        external_enabled = (
            os.getenv("TRADERIA_MT5_REPORT_EXTERNAL_PROCESS_ENABLED", "0").strip()
            == "1"
        )
        inside_worker = (
            os.getenv("TRADERIA_MT5_REPORT_INPROCESS_WORKER", "0").strip() == "1"
        )
        if external_enabled and not inside_worker:
            external = self._get_mt5_trade_audit_report_external()
            if external is not None:
                merged = self._merge_lightweight_open_positions(external)
                object.__setattr__(self, "mt5_trade_audit_report_cache", merged)
                self._save_mt5_trade_audit_report_snapshot(merged)
                return merged
            cached = self.mt5_trade_audit_report_cache
            if cached is None or not self._mt5_trade_audit_has_closed_rows(cached):
                persisted = self._load_mt5_trade_audit_report_snapshot()
                if persisted is not None:
                    cached = persisted
            if cached is not None:
                merged = self._merge_lightweight_open_positions(cached)
                object.__setattr__(self, "mt5_trade_audit_report_cache", merged)
                return merged
            lightweight = self._lightweight_open_positions_report()
            if lightweight is not None:
                object.__setattr__(
                    self,
                    "mt5_trade_audit_report_cache",
                    lightweight,
                )
                return lightweight
            local_records = self._read_mt5_demo_execution_jsonl()
            accepted_records = [
                record for record in local_records if bool(record.get("accepted"))
            ]
            return DashboardMT5TradeAuditViewModel(
                total_local_records=len(local_records),
                total_accepted_local=len(accepted_records),
                mt5_connection_status="AQUECENDO",
                message=(
                    "Sonda externa MT5 ainda sem resposta; a interface permanece "
                    "leve e preservara o ultimo relatorio valido."
                ),
            )
        return self._get_mt5_trade_audit_report_inline()

    def _merge_lightweight_open_positions(
        self,
        report: DashboardMT5TradeAuditViewModel,
    ) -> DashboardMT5TradeAuditViewModel:
        """Atualiza posicoes abertas sem reler todo o historico MT5."""
        lightweight = self._lightweight_open_positions_report(report)
        if lightweight is None:
            return self._with_mt5_position_profit_peaks(report)
        open_statuses = {"ABERTA", "ORDEM_ABERTA"}
        closed_rows = [
            row
            for row in report.rows
            if str(row.operation_status or "").upper() not in open_statuses
        ]
        merged = replace(
            report,
            rows=[*lightweight.rows, *closed_rows],
            mt5_connection_status="CONNECTED",
            last_update=lightweight.last_update,
            mt5_source=lightweight.mt5_source,
            message=lightweight.message,
        )
        return self._with_mt5_position_profit_peaks(merged)

    def _lightweight_open_positions_report(
        self,
        base_report: DashboardMT5TradeAuditViewModel | None = None,
    ) -> DashboardMT5TradeAuditViewModel | None:
        """Le somente positions_get e preserva metadados auditados por ticket."""
        try:
            self._enable_mt5_demo_provider()
            provider = self.demo_robot_execution_service.provider
            positions = list(provider.list_open_positions() or [])
        except (AttributeError, ImportError, OSError, RuntimeError, TypeError):
            return None
        if not positions:
            return None

        peaks = self.mt5_position_profit_peak_store.observe_positions(positions)

        existing_by_ticket = {
            int(ticket): row
            for row in list(getattr(base_report, "rows", []) or [])
            if (ticket := getattr(row, "mt5_ticket", None)) is not None
        }
        rows = [
            self._lightweight_open_position_row(
                position,
                existing_by_ticket.get(
                    int(getattr(position, "ticket", 0) or 0)
                ),
                peaks.get(int(getattr(position, "ticket", 0) or 0)),
            )
            for position in positions
        ]
        rows.sort(key=lambda row: str(row.timestamp), reverse=True)
        now = datetime.now(timezone.utc).isoformat()
        return DashboardMT5TradeAuditViewModel(
            rows=rows,
            total_local_records=int(
                getattr(base_report, "total_local_records", 0) or 0
            ),
            total_accepted_local=int(
                getattr(base_report, "total_accepted_local", 0) or 0
            ),
            total_audited=int(getattr(base_report, "total_audited", 0) or 0),
            total_matched=int(getattr(base_report, "total_matched", 0) or 0),
            total_mismatched=int(
                getattr(base_report, "total_mismatched", 0) or 0
            ),
            mt5_connection_status="CONNECTED",
            mt5_account_balance=float(
                getattr(base_report, "mt5_account_balance", 0.0) or 0.0
            ),
            equity_curve_default_start_date=str(
                getattr(
                    base_report,
                    "equity_curve_default_start_date",
                    "2026-07-22",
                )
                or "2026-07-22"
            ),
            last_update=now,
            source=str(
                getattr(base_report, "source", ".traderia/mt5_demo_execution.jsonl")
            ),
            mt5_source="MetaTrader5 positions_get (leitura leve)",
            message=f"{len(rows)} posicoes abertas atualizadas pela leitura leve MT5.",
        )

    def _lightweight_open_position_row(
        self,
        position: object,
        existing: DashboardMT5TradeAuditRowViewModel | None,
        peak: MT5PositionProfitPeak | None = None,
    ) -> DashboardMT5TradeAuditRowViewModel:
        ticket = int(getattr(position, "ticket", 0) or 0)
        symbol = str(getattr(position, "symbol", "N/D") or "N/D").upper()
        side = self._mt5_side_from_type(getattr(position, "type", None))
        volume = float(getattr(position, "volume", 0.0) or 0.0)
        entry = float(getattr(position, "price_open", 0.0) or 0.0)
        current = float(getattr(position, "price_current", 0.0) or 0.0)
        stop_value = float(getattr(position, "sl", 0.0) or 0.0)
        target_value = float(getattr(position, "tp", 0.0) or 0.0)
        stop = stop_value if stop_value > 0.0 else None
        target = target_value if target_value > 0.0 else None
        opened_at = self._mt5_history_time(getattr(position, "time", None))
        comment = str(getattr(position, "comment", "") or "").strip()
        model = self._mt5_model_from_position_comment(comment)
        common = {
            "timestamp": opened_at,
            "symbol": symbol,
            "side": side,
            "quantity": volume,
            "entry_price": entry,
            "stop": stop,
            "target": target,
            "local_status": "OPEN_FROM_MT5",
            "local_message": comment or "Posicao aberta confirmada pelo MT5.",
            "local_ticket": ticket,
            "mt5_found": True,
            "mt5_ticket": ticket,
            "mt5_source": "positions_get lightweight",
            "operation_status": "ABERTA",
            "mt5_symbol": symbol,
            "mt5_side": side,
            "mt5_volume": volume,
            "mt5_price": current,
            "mt5_stop": stop,
            "mt5_realized_profit": float(
                getattr(position, "profit", 0.0) or 0.0
            ),
            "mt5_peak_open_profit": (
                float(peak.peak_profit) if peak is not None else None
            ),
            "mt5_peak_open_profit_at": (
                str(peak.peak_at) if peak is not None else "N/D"
            ),
            "mt5_swap": float(getattr(position, "swap", 0.0) or 0.0),
            "mt5_time": opened_at,
            "audit_status": "MT5_OPEN",
            "audit_message": "Posicao aberta confirmada pela leitura leve MT5.",
        }
        if existing is not None:
            if str(existing.operational_model or "N/D").upper() not in {
                "",
                "N/D",
            }:
                model = existing.operational_model
            return replace(existing, operational_model=model, **common)
        return DashboardMT5TradeAuditRowViewModel(
            operational_model=model,
            position_manager_status="MONITORANDO",
            position_manager_message="Posicao aberta disponivel para acompanhamento.",
            plan_snapshot={
                "operational_model": model,
                "mt5_comment": comment,
                "source": "MT5_LIGHTWEIGHT_POSITION",
            },
            **common,
        )

    def _mt5_model_from_position_comment(self, comment: str) -> str:
        normalized = str(comment or "").upper().replace("-", " ")
        for token in normalized.split():
            if token.startswith("M") and token[1:].isdigit():
                number = int(token[1:])
                if number == 30:
                    from application.model30_learning import MODEL_30_ID
                    return MODEL_30_ID
                model = MT5_OPERATIONAL_MODEL_BY_NUMBER.get(number)
                if model is not None:
                    return model
        return "N/D"

    def _with_mt5_position_profit_peaks(
        self,
        report: DashboardMT5TradeAuditViewModel,
    ) -> DashboardMT5TradeAuditViewModel:
        candidates = {
            int(ticket)
            for row in report.rows
            for ticket in (row.mt5_ticket, row.local_ticket)
            if ticket is not None and int(ticket) > 0
        }
        peaks = self.mt5_position_profit_peak_store.get_many(candidates)
        if not peaks:
            return report
        rows: list[DashboardMT5TradeAuditRowViewModel] = []
        changed = False
        for row in report.rows:
            peak = next(
                (
                    peaks[int(ticket)]
                    for ticket in (row.mt5_ticket, row.local_ticket)
                    if ticket is not None and int(ticket) in peaks
                ),
                None,
            )
            if peak is None:
                rows.append(row)
                continue
            rows.append(
                replace(
                    row,
                    mt5_peak_open_profit=float(peak.peak_profit),
                    mt5_peak_open_profit_at=str(peak.peak_at),
                )
            )
            changed = True
        return replace(report, rows=rows) if changed else report

    def _get_mt5_trade_audit_report_external(
        self,
    ) -> DashboardMT5TradeAuditViewModel | None:
        timeout_seconds = max(
            float(os.getenv("TRADERIA_MT5_REPORT_EXTERNAL_TIMEOUT_SECONDS", "45")),
            45.0,
        )
        code = (
            "import json, os\n"
            "from dataclasses import asdict\n"
            "os.environ['TRADERIA_MT5_REPORT_INPROCESS_WORKER'] = '1'\n"
            "from application.dashboard_service import DashboardService\n"
            "report = DashboardService().get_mt5_trade_audit_report()\n"
            "print(json.dumps(asdict(report), default=str))\n"
        )
        creationflags = (
            getattr(subprocess, "CREATE_NO_WINDOW", 0)
            if sys.platform.startswith("win")
            else 0
        )
        slot_wait_seconds = max(
            float(
                os.getenv(
                    "TRADERIA_MT5_REPORT_EXTERNAL_SLOT_WAIT_SECONDS",
                    "2",
                )
            ),
            0.05,
        )
        process: subprocess.Popen[str] | None = None
        with mt5_report_process_slot(timeout=slot_wait_seconds) as cancelled:
            if cancelled is None:
                return None
            try:
                process = subprocess.Popen(
                    [sys.executable, "-c", code],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    creationflags=creationflags,
                )
                deadline = time.monotonic() + timeout_seconds
                while True:
                    if cancelled.is_set():
                        terminate_process_tree(process)
                        return None
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        raise subprocess.TimeoutExpired("MT5 report", timeout_seconds)
                    try:
                        stdout, _stderr = process.communicate(timeout=min(0.1, remaining))
                        break
                    except subprocess.TimeoutExpired:
                        continue
            except (OSError, subprocess.TimeoutExpired):
                if process is not None:
                    try:
                        process.kill()
                        process.wait(timeout=1.0)
                    except (OSError, subprocess.TimeoutExpired):
                        pass
                return None
        output = (stdout or "").strip().splitlines()
        if not output:
            return None
        try:
            payload = json.loads(output[-1])
            rows = [
                DashboardMT5TradeAuditRowViewModel(**dict(row))
                for row in list(payload.pop("rows", []))
            ]
            return DashboardMT5TradeAuditViewModel(rows=rows, **payload)
        except (json.JSONDecodeError, TypeError, ValueError):
            return None

    from application.supervisor_report_repair import report_write_guard

    @report_write_guard
    def _save_mt5_trade_audit_report_snapshot(
        self,
        report: DashboardMT5TradeAuditViewModel,
    ) -> None:
        """Persiste o ultimo relatorio completo sem bloquear sua leitura futura."""
        if os.getenv("PYTEST_CURRENT_TEST"):
            return
        signature = self._mt5_trade_audit_closed_rows_signature(report)
        if signature == self.mt5_trade_audit_snapshot_signature:
            return
        target = _MT5_TRADE_AUDIT_SNAPSHOT_PATH
        temporary = target.with_name(
            f"{target.name}.{os.getpid()}.{threading.get_ident()}.tmp"
        )
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            temporary.write_text(
                json.dumps(asdict(report), ensure_ascii=False, default=str),
                encoding="utf-8",
            )
            temporary.replace(target)
        except OSError:
            try:
                temporary.unlink(missing_ok=True)
            except OSError:
                pass
            return
        object.__setattr__(
            self,
            "mt5_trade_audit_snapshot_signature",
            signature,
        )

    def _load_mt5_trade_audit_report_snapshot(
        self,
    ) -> DashboardMT5TradeAuditViewModel | None:
        """Restaura curvas encerradas enquanto a sonda MT5 estiver ocupada."""
        target = _MT5_TRADE_AUDIT_SNAPSHOT_PATH
        try:
            payload = json.loads(target.read_text(encoding="utf-8"))
            rows = [
                DashboardMT5TradeAuditRowViewModel(**dict(row))
                for row in list(payload.pop("rows", []))
            ]
            report = DashboardMT5TradeAuditViewModel(rows=rows, **payload)
            object.__setattr__(
                self,
                "mt5_trade_audit_snapshot_signature",
                self._mt5_trade_audit_closed_rows_signature(report),
            )
            return report
        except (OSError, json.JSONDecodeError, TypeError, ValueError):
            return None

    def _mt5_trade_audit_closed_rows_signature(
        self,
        report: DashboardMT5TradeAuditViewModel,
    ) -> str:
        """Assina apenas o historico fechado para evitar escrita a cada tick."""
        open_statuses = {"ABERTA", "ORDEM_ABERTA"}
        rows = [
            (
                getattr(row, "mt5_ticket", None),
                getattr(row, "local_ticket", None),
                str(getattr(row, "operation_status", "") or "").upper(),
                str(getattr(row, "operational_model", "") or ""),
                float(getattr(row, "mt5_realized_profit", 0.0) or 0.0),
                getattr(row, "mt5_peak_open_profit", None),
                str(getattr(row, "mt5_peak_open_profit_at", "") or ""),
                float(getattr(row, "mt5_commission", 0.0) or 0.0),
                float(getattr(row, "mt5_swap", 0.0) or 0.0),
                float(getattr(row, "mt5_fee", 0.0) or 0.0),
                str(getattr(row, "mt5_time", "") or ""),
            )
            for row in report.rows
            if str(getattr(row, "operation_status", "") or "").upper()
            not in open_statuses
        ]
        encoded = json.dumps(
            rows,
            ensure_ascii=True,
            separators=(",", ":"),
            default=str,
        ).encode("utf-8")
        return hashlib.sha256(encoded).hexdigest()

    def _mt5_trade_audit_has_closed_rows(
        self,
        report: DashboardMT5TradeAuditViewModel,
    ) -> bool:
        open_statuses = {"ABERTA", "ORDEM_ABERTA"}
        return any(
            str(getattr(row, "operation_status", "") or "").upper()
            not in open_statuses
            for row in report.rows
        )

    def _get_mt5_trade_audit_report_inline(self) -> DashboardMT5TradeAuditViewModel:
        """Confronta ordens originadas no TraderIA com historico read-only do MT5."""
        local_records = self._read_mt5_demo_execution_jsonl()
        accepted_records = [
            record for record in local_records if bool(record.get("accepted"))
        ]
        mt5_history, mt5_status, mt5_message = self._load_mt5_trade_history()
        audit_available = mt5_status in {"CONNECTED", "SEM_HISTORICO"}
        position_manager_audit = self._read_position_manager_audit_index()
        rows = [
            self._mt5_trade_audit_row(record, mt5_history, position_manager_audit)
            for record in accepted_records
        ]
        rows.extend(self._mt5_only_trade_audit_rows(rows, mt5_history))
        if not audit_available:
            rows = [
                replace(
                    row,
                    operation_status="AGUARDANDO_MT5",
                    audit_status="PENDENTE",
                    audit_message=(
                        "Auditoria pendente: fonte MT5 temporariamente "
                        f"indisponivel ({mt5_message})."
                    ),
                )
                for row in rows
            ]
        rows.sort(key=lambda row: str(row.timestamp), reverse=True)
        total_matched = sum(1 for row in rows if row.audit_status == "CONFERE")
        total_mismatched = (
            sum(
                1
                for row in rows
                if row.audit_status not in {"CONFERE", "PENDENTE"}
            )
            if audit_available
            else 0
        )
        return DashboardMT5TradeAuditViewModel(
            rows=rows,
            total_local_records=len(local_records),
            total_accepted_local=len(accepted_records),
            total_audited=len(rows) if audit_available else 0,
            total_matched=total_matched,
            total_mismatched=total_mismatched,
            mt5_connection_status=mt5_status,
            mt5_account_balance=(
                self._load_mt5_account_balance() if audit_available else 0.0
            ),
            equity_curve_default_start_date="2026-07-22",
            last_update=datetime.now(timezone.utc).isoformat(),
            message=mt5_message,
        )

    def _load_mt5_account_balance(self) -> float:
        try:
            mt5 = _import_mt5_module()
        except ImportError:
            return 0.0
        except Exception:
            return 0.0
        session_ok, _session_message = _ensure_mt5_inline_session(mt5)
        if not session_ok:
            return 0.0
        account_info = getattr(mt5, "account_info", None)
        if not callable(account_info):
            return 0.0
        account = account_info()
        return float(getattr(account, "balance", 0.0) or 0.0)

    def _read_mt5_demo_execution_jsonl(self) -> list[dict[str, Any]]:
        path = execution_log_path()
        if not path.exists():
            object.__setattr__(self, "mt5_demo_execution_records_cache", [])
            object.__setattr__(self, "mt5_demo_execution_records_cache_offset", 0)
            return []
        cache_key = str(path.resolve())
        with _MT5_EXECUTION_LOG_CACHE_LOCK:
            size = int(path.stat().st_size)
            offset, records = _MT5_EXECUTION_LOG_CACHE.get(cache_key, (0, []))
            if size < offset:
                offset = 0
                records = []
            if size > offset:
                with path.open("rb") as source:
                    source.seek(offset)
                    chunk = source.read()
                complete_length = chunk.rfind(b"\n") + 1
                if complete_length > 0:
                    for raw_line in chunk[:complete_length].splitlines():
                        if not raw_line.strip():
                            continue
                        try:
                            payload = json.loads(raw_line.decode("utf-8"))
                        except (UnicodeDecodeError, json.JSONDecodeError):
                            continue
                        if isinstance(payload, dict):
                            if (
                                "accepted" in payload
                                and not bool(payload.get("accepted"))
                            ):
                                records.append({"accepted": False})
                            else:
                                records.append(payload)
                    offset += complete_length
                    _MT5_EXECUTION_LOG_CACHE[cache_key] = (offset, records)
            object.__setattr__(self, "mt5_demo_execution_records_cache", records)
            object.__setattr__(
                self,
                "mt5_demo_execution_records_cache_offset",
                offset,
            )
            return list(records)

    def _iter_mt5_demo_execution_jsonl_reverse(
        self,
    ) -> Iterator[dict[str, Any]]:
        """Le o log do fim e evita materializar todo o historico no ciclo leve."""
        path = execution_log_path()
        if not path.exists():
            return

        block_size = 64 * 1024
        with path.open("rb") as source:
            position = source.seek(0, os.SEEK_END)
            pending = b""
            while position > 0:
                read_size = min(block_size, position)
                position -= read_size
                source.seek(position)
                pending = source.read(read_size) + pending
                lines = pending.split(b"\n")
                pending = lines[0]
                for raw_line in reversed(lines[1:]):
                    payload = self._decode_mt5_demo_execution_log_line(raw_line)
                    if payload is not None:
                        yield payload

            payload = self._decode_mt5_demo_execution_log_line(pending)
            if payload is not None:
                yield payload

    @staticmethod
    def _decode_mt5_demo_execution_log_line(
        raw_line: bytes,
    ) -> dict[str, Any] | None:
        if not raw_line.strip():
            return None
        try:
            payload = json.loads(raw_line.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return None
        return payload if isinstance(payload, dict) else None

    def _load_mt5_trade_history(self) -> tuple[dict[int, dict[str, Any]], str, str]:
        try:
            mt5 = _import_mt5_module()
        except ImportError:
            return {}, "INDISPONIVEL", "Biblioteca MetaTrader5 indisponivel."
        except Exception as exc:
            return {}, "INDISPONIVEL", f"Falha ao carregar MetaTrader5: {exc}"
        session_ok, session_message = _ensure_mt5_inline_session(mt5)
        if not session_ok:
            return (
                {},
                "AQUECENDO",
                f"Sessao MT5 ainda indisponivel: {session_message}",
            )
        start, end = self._mt5_trade_history_query_window()
        current_trades: dict[int, dict[str, Any]] = {}
        positions = self._merge_mt5_current_positions(mt5, current_trades) or []
        self.mt5_position_profit_peak_store.observe_positions(positions)
        self._merge_mt5_current_orders(mt5, current_trades)
        current_tickets = set(current_trades)

        cache = dict(self.mt5_trade_history_cache)
        accepted_tickets = self._accepted_mt5_local_tickets()
        refresh_history = self._should_refresh_mt5_trade_history(
            accepted_tickets=accepted_tickets,
            current_tickets=current_tickets,
            cached_history=cache,
        )

        if refresh_history:
            cache = {}
            self._merge_mt5_history_orders(mt5, start, end, cache)
            self._merge_mt5_history_deals(mt5, start, end, cache)
            object.__setattr__(self, "mt5_trade_history_cache", cache)
            object.__setattr__(self, "mt5_trade_history_cache_status", "ATUALIZADO")
            object.__setattr__(
                self,
                "mt5_trade_history_cache_message",
                "Historico MT5 atualizado por nova transicao ou cache ausente.",
            )
        else:
            object.__setattr__(self, "mt5_trade_history_cache_status", "CACHE")
            object.__setattr__(
                self,
                "mt5_trade_history_cache_message",
                "Historico MT5 mantido em cache; negociacoes abertas atualizadas.",
            )

        object.__setattr__(self, "mt5_trade_open_ticket_cache", current_tickets)

        history = dict(cache)
        for ticket, payload in current_trades.items():
            history[ticket] = {
                **history.get(ticket, {}),
                **payload,
            }

        self._attach_mt5_position_profit_peaks(history)

        if not history:
            return history, "SEM_HISTORICO", "MT5 conectado, mas sem historico retornado."
        return (
            history,
            "CONNECTED",
            self.mt5_trade_history_cache_message,
        )

    def _mt5_trade_history_query_window(self) -> tuple[datetime, datetime]:
        return datetime(2000, 1, 1), datetime.now() + timedelta(days=1)

    def _accepted_mt5_local_tickets(self) -> set[int]:
        tickets: set[int] = set()
        for record in self._read_mt5_demo_execution_jsonl():
            if not bool(record.get("accepted")):
                continue
            ticket = self._int_or_none(record.get("ticket"))
            if ticket is not None:
                tickets.add(ticket)
        return tickets

    def _should_refresh_mt5_trade_history(
        self,
        *,
        accepted_tickets: set[int],
        current_tickets: set[int],
        cached_history: dict[int, dict[str, Any]],
    ) -> bool:
        if not cached_history:
            return True
        previously_open = set(self.mt5_trade_open_ticket_cache)
        if previously_open - current_tickets:
            return True
        unresolved_tickets = accepted_tickets - current_tickets - set(cached_history)
        return bool(unresolved_tickets)

    def _merge_mt5_current_positions(
        self,
        mt5: object,
        history: dict[int, dict[str, Any]],
    ) -> list[object]:
        positions_get = getattr(mt5, "positions_get", None)
        if not callable(positions_get):
            return []
        positions = list(positions_get() or [])
        for position in positions:
            data = self._mt5_namedtuple_dict(position)
            ticket = self._int_or_none(data.get("ticket"))
            if ticket is None:
                continue
            self._merge_mt5_trade_payload(
                history,
                ticket,
                self._mt5_history_payload(data, ticket, source="POSITION"),
            )
        return positions

    def _attach_mt5_position_profit_peaks(
        self,
        history: dict[int, dict[str, Any]],
    ) -> None:
        tickets = {
            int(candidate)
            for ticket, payload in history.items()
            for candidate in (
                ticket,
                self._int_or_none(payload.get("ticket")),
                self._int_or_none(payload.get("position_id")),
                self._int_or_none(payload.get("order")),
            )
            if candidate is not None and int(candidate) > 0
        }
        peaks = self.mt5_position_profit_peak_store.get_many(tickets)
        if not peaks:
            return
        closing_samples: list[tuple[int, str, float, str]] = []
        for ticket, payload in history.items():
            if self._mt5_operation_status(payload) != "FECHADA/HISTORICO":
                continue
            matched_ticket = next(
                (
                    int(candidate)
                    for candidate in (
                        ticket,
                        self._int_or_none(payload.get("ticket")),
                        self._int_or_none(payload.get("position_id")),
                        self._int_or_none(payload.get("order")),
                    )
                    if candidate is not None and int(candidate) in peaks
                ),
                None,
            )
            if matched_ticket is None:
                continue
            closing_samples.append(
                (
                    matched_ticket,
                    str(payload.get("symbol") or peaks[matched_ticket].symbol),
                    float(payload.get("profit") or 0.0),
                    str(payload.get("time") or datetime.now(timezone.utc).isoformat()),
                )
            )
        if closing_samples:
            peaks.update(
                self.mt5_position_profit_peak_store.raise_existing_peaks(
                    closing_samples
                )
            )
        for ticket, payload in history.items():
            peak = next(
                (
                    peaks[int(candidate)]
                    for candidate in (
                        ticket,
                        self._int_or_none(payload.get("ticket")),
                        self._int_or_none(payload.get("position_id")),
                        self._int_or_none(payload.get("order")),
                    )
                    if candidate is not None and int(candidate) in peaks
                ),
                None,
            )
            if peak is not None:
                payload["peak_open_profit"] = float(peak.peak_profit)
                payload["peak_open_profit_at"] = str(peak.peak_at)

    def _merge_mt5_current_orders(
        self,
        mt5: object,
        history: dict[int, dict[str, Any]],
    ) -> None:
        orders_get = getattr(mt5, "orders_get", None)
        if not callable(orders_get):
            return
        orders = orders_get() or []
        for order in orders:
            data = self._mt5_namedtuple_dict(order)
            ticket = self._int_or_none(data.get("ticket"))
            if ticket is None:
                continue
            self._merge_mt5_trade_payload(
                history,
                ticket,
                self._mt5_history_payload(data, ticket, source="ORDER_OPEN"),
            )

    def _merge_mt5_history_orders(
        self,
        mt5: object,
        start: datetime,
        end: datetime,
        history: dict[int, dict[str, Any]],
    ) -> None:
        orders_get = getattr(mt5, "history_orders_get", None)
        if not callable(orders_get):
            return
        orders = orders_get(start, end) or []
        for order in orders:
            data = self._mt5_namedtuple_dict(order)
            ticket = self._int_or_none(data.get("ticket"))
            if ticket is None:
                continue
            self._merge_mt5_trade_payload(
                history,
                ticket,
                self._mt5_history_payload(data, ticket, source="ORDER"),
            )

    def _merge_mt5_history_deals(
        self,
        mt5: object,
        start: datetime,
        end: datetime,
        history: dict[int, dict[str, Any]],
    ) -> None:
        deals_get = getattr(mt5, "history_deals_get", None)
        if not callable(deals_get):
            return
        deals = deals_get(start, end) or []
        for deal in deals:
            data = self._mt5_namedtuple_dict(deal)
            deal_ticket = self._int_or_none(data.get("ticket"))
            order_ticket = self._int_or_none(data.get("order"))
            payload = self._mt5_history_payload(
                data,
                deal_ticket,
                source="DEAL",
            )
            position_ticket = self._int_or_none(data.get("position_id"))
            # Entry order and position often share a ticket. Merge that key
            # once, otherwise its opening commission is counted twice.
            for reference_ticket in {deal_ticket, order_ticket} - {None, position_ticket}:
                self._merge_mt5_trade_payload(history, reference_ticket, payload)
            if position_ticket is not None:
                self._merge_mt5_trade_payload(
                    history,
                    position_ticket,
                    payload,
                    aggregate_profit=True,
                )

    def _merge_mt5_trade_payload(
        self,
        history: dict[int, dict[str, Any]],
        ticket: int,
        payload: dict[str, Any],
        aggregate_profit: bool = False,
    ) -> None:
        existing = history.get(ticket, {})
        existing_profit = float(existing.get("profit") or 0.0)
        payload_profit = float(payload.get("profit") or 0.0)
        existing_commission = float(existing.get("commission") or 0.0)
        payload_commission = float(payload.get("commission") or 0.0)
        existing_swap = float(existing.get("swap") or 0.0)
        payload_swap = float(payload.get("swap") or 0.0)
        existing_fee = float(existing.get("fee") or 0.0)
        payload_fee = float(payload.get("fee") or 0.0)
        merged = {**existing, **payload}
        # Broker exits carry SL/TP comments; retain the opening identity.
        if existing.get("entry_comment"):
            merged["entry_comment"] = existing["entry_comment"]
        if existing.get("source") in {"POSITION", "ORDER_OPEN"}:
            merged["source"] = existing.get("source")
            merged["profit"] = existing.get("profit", merged.get("profit", 0.0))
            merged["commission"] = existing.get(
                "commission",
                merged.get("commission", 0.0),
            )
            merged["swap"] = existing.get("swap", merged.get("swap", 0.0))
            merged["fee"] = existing.get("fee", merged.get("fee", 0.0))
            merged["open_cost"] = float(merged.get("commission") or 0.0) + float(
                merged.get("swap") or 0.0
            ) + float(
                merged.get("fee") or 0.0
            )
            merged["time"] = existing.get("time", merged.get("time", "N/D"))
        elif aggregate_profit:
            merged["source"] = "DEAL"
            merged["profit"] = existing_profit + payload_profit
            merged["commission"] = existing_commission + payload_commission
            merged["swap"] = existing_swap + payload_swap
            merged["fee"] = existing_fee + payload_fee
            merged["open_cost"] = (
                float(merged.get("commission") or 0.0)
                + float(merged.get("swap") or 0.0)
                + float(merged.get("fee") or 0.0)
            )
            for key in ("symbol", "side", "volume", "price"):
                # Once a pending order fills, use the entry deal's actual
                # BUY/SELL identity, volume and fill price, not BUY/SELL STOP.
                if existing.get("source") == "ORDER" and key != "symbol":
                    continue
                current = existing.get(key)
                if current not in (None, "", "N/D", 0, 0.0):
                    merged[key] = current
        else:
            merged["open_cost"] = float(merged.get("commission") or 0.0) + float(
                merged.get("swap") or 0.0
            ) + float(
                merged.get("fee") or 0.0
            )
        if existing.get("source") in {"POSITION", "ORDER_OPEN"}:
            merged["projected_open_cost"] = existing.get(
                "projected_open_cost",
                merged.get("projected_open_cost", merged.get("open_cost", 0.0)),
            )
        elif "projected_open_cost" not in merged:
            merged["projected_open_cost"] = merged.get("open_cost", 0.0)
        merged["history_key"] = ticket
        history[ticket] = merged

    def _mt5_namedtuple_dict(self, item: object) -> dict[str, Any]:
        as_dict = getattr(item, "_asdict", None)
        if callable(as_dict):
            return dict(as_dict())
        return {
            key: getattr(item, key)
            for key in dir(item)
            if not key.startswith("_") and not callable(getattr(item, key))
        }

    def _mt5_history_payload(
        self,
        data: dict[str, Any],
        ticket: int | None,
        source: str,
    ) -> dict[str, Any]:
        side = self._mt5_side_from_type(data.get("type"), source=source)
        timestamp = data.get("time_done") or data.get("time")
        # Closed deals can arrive within the same second. Their native order
        # determines the equity pivots, so retain MT5 millisecond precision.
        if source == "DEAL" and data.get("time_msc"):
            timestamp = int(data["time_msc"]) / 1000
        cost_components = CostManager.trade_cost_components(data)
        return {
            "ticket": ticket,
            "comment": str(data.get("comment") or ""),
            "entry_comment": str(data.get("comment") or "") if (
                source in {"POSITION", "ORDER_OPEN", "ORDER"}
                or (source == "DEAL" and data.get("entry") == 0)
            ) else "",
            "source": source,
            "symbol": str(data.get("symbol") or "N/D"),
            "side": side,
            "volume": float(
                data.get("volume_initial")
                or data.get("volume")
                or data.get("volume_current")
                or 0
            ),
            "price": float(
                data.get("price_open")
                or data.get("price")
                or data.get("price_current")
                or 0
            ),
            "profit": float(data.get("profit") or 0),
            "stop": self._float_or_none(data.get("sl")),
            "commission": cost_components["commission"],
            "swap": cost_components["swap"],
            "fee": cost_components["fee"],
            "open_cost": cost_components["open_cost"],
            "projected_open_cost": self._projected_open_cost_from_mt5_payload(
                data,
                cost_components,
            ),
            "net_profit": cost_components["net_profit"],
            "time": self._mt5_history_time(timestamp),
            "position_id": self._int_or_none(data.get("position_id")),
            "order": self._int_or_none(data.get("order")),
            "entry": self._int_or_none(data.get("entry")),
        }

    def _projected_open_cost_from_mt5_payload(
        self,
        data: dict[str, Any],
        cost_components: dict[str, float],
    ) -> float:
        """Projeta custo round-turn aberto: corretagem ida/volta + swap/fee MT5."""
        volume = self._float_or_none(
            data.get("volume")
            or data.get("volume_initial")
            or data.get("volume_current")
        )
        if volume is None or volume <= 0:
            return float(cost_components.get("open_cost") or 0.0)
        try:
            commission_per_lot_side = float(
                os.getenv("TRADERIA_FX_COMMISSION_PER_LOT_SIDE_USD", "3.5")
            )
        except ValueError:
            commission_per_lot_side = 3.5
        round_turn_commission = -abs(float(volume) * commission_per_lot_side * 2.0)
        return (
            round_turn_commission
            + float(cost_components.get("swap") or 0.0)
            + float(cost_components.get("fee") or 0.0)
        )

    def _mt5_trade_audit_row(
        self,
        record: dict[str, Any],
        mt5_history: dict[int, dict[str, Any]],
        position_manager_audit: dict[str, dict[str, Any]] | None = None,
    ) -> DashboardMT5TradeAuditRowViewModel:
        local_ticket = self._int_or_none(record.get("ticket"))
        plan_snapshot = self._plan_snapshot_from_record(record)
        mt5_record = mt5_history.get(local_ticket or -1)
        position_manager_record = self._position_manager_record_for_trade(
            record,
            mt5_record,
            position_manager_audit or {},
        )
        position_manager_reason = self._position_manager_exit_reason(
            position_manager_record
        )
        entry_setup = self._entry_setup_from_record(record)
        exit_setup = self._exit_setup_from_record(record)
        position_manager_action = self._position_manager_field(
            position_manager_record, "action"
        )
        position_manager_status = self._position_manager_field(
            position_manager_record, "status"
        )
        position_manager_message = self._position_manager_field(
            position_manager_record, "message"
        )
        beta_strength_score = self._float_or_none(
            (position_manager_record or {}).get("beta_strength_score")
        ) or 0.0
        beta_confirmation_count = int(
            (position_manager_record or {}).get("beta_confirmation_count") or 0
        )
        beta_state_duration = int(
            (position_manager_record or {}).get("beta_state_duration") or 0
        )
        stop_movel_acionado = self._position_manager_stop_moved(
            position_manager_record
        )
        if mt5_record is None:
            return DashboardMT5TradeAuditRowViewModel(
                timestamp=str(record.get("timestamp") or "N/D"),
                symbol=str(record.get("symbol") or "N/D"),
                side=str(record.get("side") or "N/D"),
                quantity=float(record.get("quantity") or 0),
                entry_price=float(record.get("entry_price") or 0),
                stop=self._float_or_none(record.get("stop")),
                target=self._float_or_none(record.get("target")),
                projected_profit=self._projected_profit_from_local_record(record),
                projected_loss=self._projected_loss_from_local_record(record),
                local_status=str(record.get("status") or "N/D"),
                local_message=str(record.get("message") or "N/D"),
                local_ticket=local_ticket,
                mt5_source="N/D",
                operation_status="NAO_ENCONTRADA",
                audit_status="NAO_ENCONTRADO_MT5",
                audit_message="Ticket local aceito nao encontrado no historico MT5.",
                alpha_id=str(record.get("alpha_id") or "ALPHA001"),
                alpha_version=str(record.get("alpha_version") or "N/D"),
                timeframe=self._timeframe_from_mt5_execution_record(record),
                risk_reward=self._risk_reward_from_mt5_execution_record(record),
                beta_id=str(
                    record.get("beta_id")
                    or (position_manager_record or {}).get("beta_id")
                    or "BETA001"
                ),
                beta_version=str(
                    record.get("beta_version")
                    or (position_manager_record or {}).get("beta_version")
                    or "BETA v1"
                ),
                beta_mode=str(
                    record.get("beta_mode")
                    or (position_manager_record or {}).get("beta_mode")
                    or "PROTECT_ONLY"
                ),
                operational_model=str(record.get("operational_model") or "N/D"),
                beta_strength_score=beta_strength_score,
                beta_confirmation_count=beta_confirmation_count,
                beta_state_duration=beta_state_duration,
                beta_ema14_value=self._float_or_none(
                    (position_manager_record or {}).get("beta_ema14_value")
                ),
                beta_ema14_slope=self._float_or_none(
                    (position_manager_record or {}).get("beta_ema14_slope")
                ),
                beta_momentum_14=self._float_or_none(
                    (position_manager_record or {}).get("beta_momentum_14")
                ),
                beta_atr_14=self._float_or_none(
                    (position_manager_record or {}).get("beta_atr_14")
                ),
                beta_atr_relative_change=self._float_or_none(
                    (position_manager_record or {}).get("beta_atr_relative_change")
                ),
                beta_structure_signal=str(
                    (position_manager_record or {}).get("beta_structure_signal")
                    or "N/D"
                ),
                beta_evaluated_at=str(
                    (position_manager_record or {}).get("beta_evaluated_at")
                    or "N/D"
                ),
                beta_closed_candle_time=str(
                    (position_manager_record or {}).get("beta_closed_candle_time")
                    or "N/D"
                ),
                dynamic_exit_policy=str(
                    record.get("dynamic_exit_policy") or record.get("stop_management") or "N/D"
                ),
                dynamic_exit_action=str(
                    record.get("dynamic_exit_action") or "N/D"
                ),
                dynamic_exit_reason=str(
                    record.get("dynamic_exit_reason") or "N/D"
                ),
                dynamic_exit_confidence=self._float_or_none(
                    record.get("dynamic_exit_confidence")
                )
                or 0.0,
                dynamic_exit_market_state=str(
                    record.get("dynamic_exit_market_state") or "NO_POSITION"
                ),
                dynamic_exit_r_multiple=self._float_or_none(
                    record.get("dynamic_exit_r_multiple")
                )
                or 0.0,
                dynamic_exit_candidate_stop=self._float_or_none(
                    record.get("dynamic_exit_candidate_stop")
                ),
                dynamic_exit_allowed_to_execute_demo=bool(
                    record.get("dynamic_exit_allowed_to_execute_demo") is True
                ),
                dynamic_exit_executed_action=str(
                    record.get("dynamic_exit_executed_action") or "NONE"
                ),
                dynamic_exit_final_result="NAO_ENCONTRADO_MT5",
                final_exit_reason=(
                    position_manager_reason
                    or str(record.get("final_exit_reason") or "N/D")
                ),
                entry_setup=entry_setup,
                exit_setup=exit_setup,
                position_manager_action=position_manager_action,
                position_manager_status=position_manager_status,
                position_manager_message=position_manager_message,
                stop_movel_acionado=stop_movel_acionado,
                plan_snapshot=plan_snapshot,
            )
        checks = self._mt5_trade_checks(record, mt5_record)
        status = "CONFERE" if all(checks.values()) else "DIVERGENTE"
        message = (
            "Registro local confere com historico MT5."
            if status == "CONFERE"
            else "Divergencia: "
            + ", ".join(key for key, value in checks.items() if not value)
        )
        return DashboardMT5TradeAuditRowViewModel(
            timestamp=str(record.get("timestamp") or "N/D"),
            symbol=str(record.get("symbol") or "N/D"),
            side=str(record.get("side") or "N/D"),
            quantity=float(record.get("quantity") or 0),
            entry_price=float(record.get("entry_price") or 0),
            stop=self._float_or_none(record.get("stop")),
            target=self._float_or_none(record.get("target")),
            projected_profit=self._projected_profit_from_local_record(record),
            projected_loss=self._projected_loss_from_local_record(
                record,
                stop_override=self._float_or_none(mt5_record.get("stop"))
                if self._mt5_operation_status(mt5_record) in {"ABERTA", "ORDEM_ABERTA"}
                else None,
            ),
            local_status=str(record.get("status") or "N/D"),
            local_message=str(record.get("message") or "N/D"),
            local_ticket=local_ticket,
            mt5_found=True,
            mt5_ticket=self._int_or_none(mt5_record.get("history_key"))
            or self._int_or_none(mt5_record.get("ticket")),
            mt5_source=str(mt5_record.get("source") or "N/D"),
            operation_status=self._mt5_operation_status(mt5_record),
            mt5_symbol=str(mt5_record.get("symbol") or "N/D"),
            mt5_side=str(mt5_record.get("side") or "N/D"),
            mt5_volume=float(mt5_record.get("volume") or 0),
            mt5_price=float(mt5_record.get("price") or 0),
            mt5_stop=self._float_or_none(mt5_record.get("stop")),
            mt5_realized_profit=float(mt5_record.get("profit") or 0),
            mt5_peak_open_profit=self._float_or_none(
                mt5_record.get("peak_open_profit")
            ),
            mt5_peak_open_profit_at=str(
                mt5_record.get("peak_open_profit_at") or "N/D"
            ),
            mt5_commission=float(mt5_record.get("commission") or 0),
            mt5_swap=float(mt5_record.get("swap") or 0),
            mt5_fee=float(mt5_record.get("fee") or 0),
            mt5_open_cost=float(mt5_record.get("open_cost") or 0),
            mt5_projected_open_cost=float(
                mt5_record.get("projected_open_cost")
                or mt5_record.get("open_cost")
                or 0
            ),
            mt5_time=str(mt5_record.get("time") or "N/D"),
            audit_status=status,
            audit_message=message,
            alpha_id=str(record.get("alpha_id") or "ALPHA001"),
            alpha_version=str(record.get("alpha_version") or "N/D"),
            timeframe=self._timeframe_from_mt5_execution_record(record),
            risk_reward=self._risk_reward_from_mt5_execution_record(record),
            beta_id=str(
                record.get("beta_id")
                or (position_manager_record or {}).get("beta_id")
                or "BETA001"
            ),
            beta_version=str(
                record.get("beta_version")
                or (position_manager_record or {}).get("beta_version")
                or "BETA v1"
            ),
            beta_mode=str(
                record.get("beta_mode")
                or (position_manager_record or {}).get("beta_mode")
                or "PROTECT_ONLY"
            ),
            operational_model=str(record.get("operational_model") or "N/D"),
            beta_strength_score=beta_strength_score,
            beta_confirmation_count=beta_confirmation_count,
            beta_state_duration=beta_state_duration,
            beta_ema14_value=self._float_or_none(
                (position_manager_record or {}).get("beta_ema14_value")
            ),
            beta_ema14_slope=self._float_or_none(
                (position_manager_record or {}).get("beta_ema14_slope")
            ),
            beta_momentum_14=self._float_or_none(
                (position_manager_record or {}).get("beta_momentum_14")
            ),
            beta_atr_14=self._float_or_none(
                (position_manager_record or {}).get("beta_atr_14")
            ),
            beta_atr_relative_change=self._float_or_none(
                (position_manager_record or {}).get("beta_atr_relative_change")
            ),
            beta_structure_signal=str(
                (position_manager_record or {}).get("beta_structure_signal")
                or "N/D"
            ),
            beta_evaluated_at=str(
                (position_manager_record or {}).get("beta_evaluated_at") or "N/D"
            ),
            beta_closed_candle_time=str(
                (position_manager_record or {}).get("beta_closed_candle_time")
                or "N/D"
            ),
            dynamic_exit_policy=str(
                record.get("dynamic_exit_policy") or record.get("stop_management") or "N/D"
            ),
            dynamic_exit_action=str(record.get("dynamic_exit_action") or "N/D"),
            dynamic_exit_reason=str(record.get("dynamic_exit_reason") or "N/D"),
            dynamic_exit_confidence=self._float_or_none(
                record.get("dynamic_exit_confidence")
            )
            or 0.0,
            dynamic_exit_market_state=str(
                record.get("dynamic_exit_market_state") or "NO_POSITION"
            ),
            dynamic_exit_r_multiple=self._float_or_none(
                record.get("dynamic_exit_r_multiple")
            )
            or 0.0,
            dynamic_exit_candidate_stop=self._float_or_none(
                record.get("dynamic_exit_candidate_stop")
            ),
            dynamic_exit_allowed_to_execute_demo=bool(
                record.get("dynamic_exit_allowed_to_execute_demo") is True
            ),
            dynamic_exit_executed_action=str(
                record.get("dynamic_exit_executed_action") or "NONE"
            ),
            dynamic_exit_final_result=self._dynamic_exit_final_result(status, mt5_record),
            final_exit_reason=str(
                position_manager_reason
                or record.get("final_exit_reason")
                or self._dynamic_exit_final_result(status, mt5_record)
            ),
            entry_setup=entry_setup,
            exit_setup=exit_setup,
            position_manager_action=position_manager_action,
            position_manager_status=position_manager_status,
            position_manager_message=position_manager_message,
            stop_movel_acionado=stop_movel_acionado,
            plan_snapshot=plan_snapshot,
        )

    def _plan_snapshot_from_record(self, record: dict[str, Any]) -> dict[str, object]:
        snapshot = record.get("plan_snapshot")
        if isinstance(snapshot, dict):
            return dict(snapshot)
        return {}

    def _mt5_only_trade_audit_rows(
        self,
        local_rows: list[DashboardMT5TradeAuditRowViewModel],
        mt5_history: dict[int, dict[str, Any]],
    ) -> list[DashboardMT5TradeAuditRowViewModel]:
        """Inclui operacoes do MT5 que ainda nao foram casadas ao log local."""
        used_tickets = {
            ticket
            for row in local_rows
            for ticket in (row.local_ticket, row.mt5_ticket)
            if ticket is not None
        }
        rows: list[DashboardMT5TradeAuditRowViewModel] = []
        for ticket, record in mt5_history.items():
            if ticket in used_tickets:
                continue
            position_id = self._int_or_none(record.get("position_id"))
            order_ticket = self._int_or_none(record.get("order"))
            if position_id in used_tickets or order_ticket in used_tickets:
                continue
            history_key = self._int_or_none(record.get("history_key")) or ticket
            if position_id is not None and history_key != position_id:
                continue
            operation_status = self._mt5_operation_status(record)
            if operation_status not in {
                "ABERTA",
                "ORDEM_ABERTA",
                "FECHADA/HISTORICO",
            }:
                continue
            rows.append(self._mt5_only_trade_audit_row(record))
        return rows

    def _mt5_only_trade_audit_row(
        self,
        mt5_record: dict[str, Any],
    ) -> DashboardMT5TradeAuditRowViewModel:
        operation_status = self._mt5_operation_status(mt5_record)
        ticket = self._int_or_none(mt5_record.get("history_key"))
        if ticket is None:
            ticket = self._int_or_none(mt5_record.get("ticket"))
        is_open = operation_status in {"ABERTA", "ORDEM_ABERTA"}
        comment = str(mt5_record.get("entry_comment") or "")
        model, snapshot = self._mt5_recovered_entry_identity(comment)
        return DashboardMT5TradeAuditRowViewModel(
            operational_model=model,
            plan_snapshot=snapshot,
            timestamp=str(mt5_record.get("time") or "N/D"),
            symbol=str(mt5_record.get("symbol") or "N/D"),
            side=str(mt5_record.get("side") or "N/D"),
            quantity=float(mt5_record.get("volume") or 0),
            entry_price=float(mt5_record.get("price") or 0),
            projected_profit=0.0,
            projected_loss=self._projected_loss_from_mt5_record(mt5_record)
            if is_open
            else 0.0,
            local_status="MT5_ONLY",
            local_message=(
                "Posicao aberta no MT5 sem ticket local casado."
                if is_open
                else "Operacao encontrada no historico MT5 sem ticket local casado."
            ),
            local_ticket=None,
            mt5_found=True,
            mt5_ticket=ticket,
            mt5_source=str(mt5_record.get("source") or "N/D"),
            operation_status=operation_status,
            mt5_symbol=str(mt5_record.get("symbol") or "N/D"),
            mt5_side=str(mt5_record.get("side") or "N/D"),
            mt5_volume=float(mt5_record.get("volume") or 0),
            mt5_price=float(mt5_record.get("price") or 0),
            mt5_stop=self._float_or_none(mt5_record.get("stop")),
            mt5_realized_profit=float(mt5_record.get("profit") or 0),
            mt5_peak_open_profit=self._float_or_none(
                mt5_record.get("peak_open_profit")
            ),
            mt5_peak_open_profit_at=str(
                mt5_record.get("peak_open_profit_at") or "N/D"
            ),
            mt5_commission=float(mt5_record.get("commission") or 0),
            mt5_swap=float(mt5_record.get("swap") or 0),
            mt5_fee=float(mt5_record.get("fee") or 0),
            mt5_open_cost=float(mt5_record.get("open_cost") or 0),
            mt5_projected_open_cost=float(
                mt5_record.get("projected_open_cost")
                or mt5_record.get("open_cost")
                or 0
            ),
            mt5_time=str(mt5_record.get("time") or "N/D"),
            audit_status="MT5_ONLY",
            audit_message=(
                "Posicao aberta importada diretamente do MT5."
                if is_open
                else "Fechamento importado diretamente do historico MT5."
            ),
            dynamic_exit_policy="N/D",
            dynamic_exit_action="N/D",
            dynamic_exit_reason="N/D",
            dynamic_exit_confidence=0.0,
            dynamic_exit_market_state="N/D",
            dynamic_exit_r_multiple=0.0,
            dynamic_exit_candidate_stop=None,
            dynamic_exit_allowed_to_execute_demo=False,
            dynamic_exit_executed_action="NONE",
            dynamic_exit_final_result="POSICAO_ABERTA" if is_open else "MT5_ONLY",
            final_exit_reason="N/D",
            entry_setup="N/D",
            exit_setup="N/D",
            position_manager_action="N/D",
            position_manager_status="N/D",
            position_manager_message="N/D",
            stop_movel_acionado=False,
        )

    def _mt5_recovered_entry_identity(self, comment: str) -> tuple[str, dict]:
        """Recover ownership only; never infer a missing historical policy/channel."""
        model = self._mt5_model_from_position_comment(comment)
        parameters = {}
        import re
        route = re.search(r"\bM(\d+)\b", comment.upper())
        source = re.search(r"\bS(\d+)\b", comment.upper())
        if model != "N/D" and route and source:
            source_number = int(source[1])
            if int(route[1]) == 23:
                model += f"_SOURCE_M{source_number}"
            parameters["source_operational_model"] = f"MODELO_{source_number}"
            parameters["source_model_label"] = f"M{source_number}"
            if int(route[1]) == 23 and source_number == 29:
                origin = re.search(r"\bS29\s+M(\d+)\b", comment.upper())
                if origin:
                    parameters["m23_m29_origin_source"] = f"M{int(origin[1])}"
        return model, {
            "operational_model": model,
            "mt5_comment": comment,
            "source": "MT5_RECOVERED_ENTRY_COMMENT",
            "stop_management_parameters": parameters,
        }

    def _entry_setup_from_record(self, record: dict[str, Any]) -> str:
        identity = str(record.get("plan_identity") or "")
        if record.get("entry_setup"):
            return str(record.get("entry_setup"))
        if record.get("active_model"):
            return str(record.get("active_model"))
        parts = identity.split("|")
        if len(parts) >= 4 and parts[3].strip():
            return parts[3].strip()
        return str(record.get("setup") or "N/D")

    def _timeframe_from_mt5_execution_record(self, record: dict[str, Any]) -> str:
        timeframe = str(record.get("timeframe") or "").strip()
        if timeframe:
            return timeframe
        identity = str(record.get("plan_identity") or "")
        parts = [part.strip() for part in identity.split("|")]
        if len(parts) >= 2 and parts[1]:
            return parts[1]
        return "N/D"

    def _risk_reward_from_mt5_execution_record(self, record: dict[str, Any]) -> float:
        explicit = self._float_or_none(record.get("risk_reward"))
        if explicit is not None and explicit > 0:
            return explicit
        entry = self._float_or_none(record.get("entry_price"))
        stop = self._float_or_none(record.get("stop"))
        target = self._float_or_none(record.get("target"))
        if entry is None or stop is None or target is None:
            return 0.0
        risk = abs(entry - stop)
        reward = abs(target - entry)
        if risk <= 0:
            return 0.0
        return reward / risk

    def _exit_setup_from_record(self, record: dict[str, Any]) -> str:
        return str(
            record.get("exit_setup")
            or record.get("exit_policy")
            or record.get("dynamic_exit_policy")
            or record.get("stop_management")
            or "DYNAMIC_POSITION_MANAGER"
        )

    def _position_manager_field(
        self,
        record: dict[str, Any] | None,
        field: str,
    ) -> str:
        if not record:
            return "N/D"
        return str(record.get(field) or "N/D")

    def _position_manager_stop_moved(self, record: dict[str, Any] | None) -> bool:
        if not record:
            return False
        action = str(record.get("action") or "").upper()
        status = str(record.get("status") or "").upper()
        execution_status = str(record.get("execution_status") or "").upper()
        new_stop = record.get("new_stop")
        return (
            action == "STOP_MOVED"
            or status == "STOP_MOVED"
            or execution_status == "EXECUTED"
        ) and new_stop is not None

    def _read_position_manager_audit_index(self) -> dict[str, dict[str, Any]]:
        """Indexa ultimo motivo auditavel do Position Manager por ticket e simbolo."""
        current_index = self._read_position_manager_current_index()
        if current_index:
            return current_index
        path = Path(".traderia") / "position_manager.jsonl"
        if not path.exists():
            return {}
        index: dict[str, dict[str, Any]] = {}
        try:
            lines = self._read_recent_position_manager_lines(path, limit=2000)
        except OSError:
            return {}
        for line in lines:
            if not line.strip():
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not self._position_manager_record_is_exit_relevant(record):
                continue
            ticket = self._int_or_none(record.get("ticket"))
            symbol = str(record.get("symbol") or "").upper()
            if ticket is not None:
                index[f"ticket:{ticket}"] = record
            if symbol:
                index[f"symbol:{symbol}"] = record
        return index

    def _read_position_manager_current_index(self) -> dict[str, dict[str, Any]]:
        """Le snapshot leve do Position Manager sem varrer o historico pesado."""
        path = Path(".traderia") / "position_manager_current.json"
        if not path.exists():
            return {}
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            return {}
        records = payload.get("records") if isinstance(payload, dict) else None
        if not isinstance(records, dict):
            return {}
        index: dict[str, dict[str, Any]] = {}
        for key, record in records.items():
            if not isinstance(key, str) or not isinstance(record, dict):
                continue
            if not self._position_manager_record_is_exit_relevant(record):
                continue
            if key.startswith(("ticket:", "symbol:")):
                index[key] = record
            ticket = self._int_or_none(record.get("ticket"))
            symbol = str(record.get("symbol") or "").upper()
            if ticket is not None:
                index[f"ticket:{ticket}"] = record
            if symbol:
                index[f"symbol:{symbol}"] = record
        return index

    def _read_recent_position_manager_lines(
        self,
        path: Path,
        *,
        limit: int,
    ) -> list[str]:
        from collections import deque

        with path.open("r", encoding="utf-8") as file:
            return list(deque(file, maxlen=limit))

    def _position_manager_record_is_exit_relevant(
        self,
        record: dict[str, Any],
    ) -> bool:
        action = str(record.get("action") or "").upper()
        status = str(record.get("status") or "").upper()
        final_reason = str(record.get("final_exit_reason") or "").upper()
        tags = {str(tag).upper() for tag in record.get("audit_tags", []) or []}
        return (
            action in {
                "EARLY_EXIT",
                "FULL_EXIT",
                "STOP_MOVED",
                "STOP_MAINTAINED",
                "HOLD_POSITION",
                "PROTECT_POSITION",
            }
            or status in {
                "POSITION_CLOSED",
                "CLOSE_REJECTED",
                "STOP_MOVED",
                "POSITION_HELD",
                "EXECUTION_DISABLED",
            }
            or final_reason not in {"", "N/D", "NONE"}
            or bool(tags & {
                "EARLY_EXIT_CANDIDATE",
                "FULL_EXIT_EXECUTED",
                "FULL_EXIT_REJECTED",
                "STOP_MOVED",
                "STOP_MOVE_CANDIDATE",
                "STOP_MOVE_BLOCKED_BY_CONFIG",
            })
        )

    def _position_manager_record_for_trade(
        self,
        record: dict[str, Any],
        mt5_record: dict[str, Any] | None,
        index: dict[str, dict[str, Any]],
    ) -> dict[str, Any] | None:
        ticket_candidates = [
            self._int_or_none(record.get("ticket")),
            self._int_or_none(mt5_record.get("ticket")) if mt5_record else None,
            self._int_or_none(mt5_record.get("position_id")) if mt5_record else None,
            self._int_or_none(mt5_record.get("order")) if mt5_record else None,
        ]
        for ticket in ticket_candidates:
            if ticket is not None and f"ticket:{ticket}" in index:
                return index[f"ticket:{ticket}"]
        if mt5_record is not None and self._mt5_operation_status(mt5_record) == "FECHADA/HISTORICO":
            return None
        symbol = str(record.get("symbol") or "").upper()
        if symbol and f"symbol:{symbol}" in index:
            return index[f"symbol:{symbol}"]
        return None

    def _position_manager_exit_reason(
        self,
        record: dict[str, Any] | None,
    ) -> str:
        if not record:
            return ""
        final_reason = str(record.get("final_exit_reason") or "").strip()
        message = str(record.get("message") or "").strip()
        action = str(record.get("action") or "").strip()
        status = str(record.get("status") or "").strip()
        parts = []
        if final_reason and final_reason.upper() not in {"N/D", "NONE"}:
            parts.append(final_reason)
        if action and action.upper() not in {"N/D", "NONE"}:
            parts.append(action)
        if status and status.upper() not in {"N/D", "NONE"}:
            parts.append(status)
        if message and message.upper() not in {"N/D", "NONE"}:
            parts.append(message)
        return " | ".join(dict.fromkeys(parts)) or "N/D"

    def _dynamic_exit_final_result(
        self,
        audit_status: str,
        mt5_record: dict[str, Any],
    ) -> str:
        operation_status = self._mt5_operation_status(mt5_record)
        if operation_status == "ABERTA":
            return "POSICAO_ABERTA"
        if operation_status == "ORDEM_ABERTA":
            return "ORDEM_ABERTA"
        if operation_status == "FECHADA/HISTORICO":
            profit = float(mt5_record.get("profit") or 0.0)
            if profit > 0:
                return "FECHADA_LUCRO"
            if profit < 0:
                return "FECHADA_PREJUIZO"
            return "FECHADA_ZERO"
        return audit_status

    def _mt5_operation_status(self, mt5_record: dict[str, Any]) -> str:
        source = str(mt5_record.get("source") or "").upper()
        if source == "POSITION":
            return "ABERTA"
        if source == "ORDER_OPEN":
            return "ORDEM_ABERTA"
        if source == "ORDER":
            return "ORDEM_HISTORICA"
        if source == "DEAL":
            return "FECHADA/HISTORICO"
        return "NAO_ENCONTRADA"

    def _projected_profit_from_local_record(self, record: dict[str, Any]) -> float:
        side = str(record.get("side") or "").upper()
        entry = self._float_or_none(record.get("entry_price"))
        target = self._float_or_none(record.get("target"))
        if entry is None or target is None:
            return 0.0
        if side == "BUY":
            return max(0.0, self._mt5_projected_money(record, entry, target))
        if side == "SELL":
            return max(0.0, self._mt5_projected_money(record, target, entry))
        return 0.0

    def _projected_loss_from_local_record(
        self,
        record: dict[str, Any],
        *,
        stop_override: float | None = None,
    ) -> float:
        side = str(record.get("side") or "").upper()
        entry = self._float_or_none(record.get("entry_price"))
        stop = stop_override
        if stop is None:
            stop = self._float_or_none(record.get("stop"))
        if entry is None or stop is None:
            return 0.0
        return self._mt5_stop_result_money(record, side, entry, stop)

    def _projected_loss_from_mt5_record(self, mt5_record: dict[str, Any]) -> float:
        side = str(mt5_record.get("side") or "").upper()
        entry = self._float_or_none(mt5_record.get("price"))
        stop = self._float_or_none(mt5_record.get("stop"))
        if entry is None or stop is None:
            return 0.0
        record = {
            "symbol": mt5_record.get("symbol"),
            "quantity": mt5_record.get("volume"),
            "contract_size": mt5_record.get("contract_size", 100000),
        }
        return self._mt5_stop_result_money(record, side, entry, stop)

    def _mt5_stop_result_money(
        self,
        record: dict[str, Any],
        side: str,
        entry: float,
        stop: float,
    ) -> float:
        if side == "BUY":
            return self._mt5_signed_projected_money(record, stop - entry, entry, stop)
        if side == "SELL":
            return self._mt5_signed_projected_money(record, entry - stop, entry, stop)
        return 0.0

    def _mt5_signed_projected_money(
        self,
        record: dict[str, Any],
        price_delta: float,
        entry: float,
        stop: float,
    ) -> float:
        quantity = float(record.get("quantity") or 0)
        if quantity <= 0:
            return 0.0
        symbol = str(record.get("symbol") or "").upper()
        contract_size = float(record.get("contract_size") or 100000)
        gross = price_delta * quantity * contract_size
        quote_currency = symbol[-3:] if len(symbol) >= 6 else "USD"
        if quote_currency != "USD":
            conversion_price = max(abs(entry), abs(stop))
            if conversion_price > 0:
                return gross / conversion_price
        return gross

    def _mt5_projected_money(
        self,
        record: dict[str, Any],
        lower_price: float,
        higher_price: float,
    ) -> float:
        quantity = float(record.get("quantity") or 0)
        if quantity <= 0:
            return 0.0
        symbol = str(record.get("symbol") or "").upper()
        contract_size = float(record.get("contract_size") or 100000)
        gross = max(0.0, higher_price - lower_price) * quantity * contract_size
        quote_currency = symbol[-3:] if len(symbol) >= 6 else "USD"
        if quote_currency != "USD":
            conversion_price = higher_price or lower_price
            if conversion_price > 0:
                return gross / conversion_price
        return gross

    def _mt5_trade_checks(
        self,
        record: dict[str, Any],
        mt5_record: dict[str, Any],
    ) -> dict[str, bool]:
        return {
            "symbol": str(record.get("symbol")).upper()
            == str(mt5_record.get("symbol")).upper(),
            "side": str(record.get("side")).upper()
            == str(mt5_record.get("side")).upper(),
            "volume": math.isclose(
                float(record.get("quantity") or 0),
                float(mt5_record.get("volume") or 0),
                rel_tol=1e-6,
                abs_tol=1e-6,
            ),
        }

    def _mt5_side_from_type(self, value: object, *, source: str = "") -> str:
        try:
            numeric = int(value)
        except (TypeError, ValueError):
            return "N/D"
        if str(source or "").upper() in {"ORDER", "ORDER_OPEN"}:
            return {
                0: "BUY",
                1: "SELL",
                2: "BUY LIMIT",
                3: "SELL LIMIT",
                4: "BUY STOP",
                5: "SELL STOP",
                6: "BUY STOP LIMIT",
                7: "SELL STOP LIMIT",
            }.get(numeric, "N/D")
        if numeric == 0:
            return "BUY"
        if numeric == 1:
            return "SELL"
        return "N/D"

    def _mt5_history_time(self, value: object) -> str:
        try:
            return datetime.fromtimestamp(float(value), tz=timezone.utc).isoformat()
        except (TypeError, ValueError, OSError):
            return "N/D"

    def _int_or_none(self, value: object) -> int | None:
        try:
            if value is None:
                return None
            return int(value)
        except (TypeError, ValueError):
            return None

    def _float_or_none(self, value: object) -> float | None:
        try:
            if value is None:
                return None
            return float(value)
        except (TypeError, ValueError):
            return None

    def get_demo_robot_status(self) -> DashboardDemoRobotViewModel:
        """Retorna estado atual do robo MT5 demo."""
        return self.last_demo_robot_status

    def arm_demo_robot(
        self,
        pair: str = "TODOS",
        timeframe: str = "H1",
    ) -> DashboardDemoRobotViewModel:
        """Arma o robo demo temporal sem executar ordem imediatamente."""
        if not self._mt5_demo_execution_enabled():
            self.mt5_demo_robot_service.enabled = False
            object.__setattr__(
                self,
                "last_demo_robot_status",
                DashboardDemoRobotViewModel(
                    status="DISABLED",
                    message=(
                        "Robo demo nao armado. Defina "
                        "TRADERIA_DEMO_EXECUTION_ENABLED=1 para permitir "
                        "execucao somente em conta MT5 Demo."
                    ),
                    selected_pair=pair,
                    timeframe=timeframe,
                    model="TEMPORAL_DEMO_ROBOT",
                    decision="WAIT",
                    result_status="DISABLED",
                    result_message="Nenhuma ordem foi enviada ao MT5.",
                    provider="MT5_DEMO_DISABLED",
                    mt5_order_send_enabled=False,
                    audit_log=self._demo_robot_audit_rows(),
                ),
            )
            return self.last_demo_robot_status

        self.mt5_demo_robot_service.enabled = True
        object.__setattr__(
            self,
            "last_demo_robot_status",
            DashboardDemoRobotViewModel(
                status="ARMED",
                message=(
                    "Robo demo armado. Aguardando candle novo com gatilho "
                    "WAIT -> BUY/SELL e plano valido do Research Lab."
                ),
                selected_pair=pair,
                timeframe=timeframe,
                model="TEMPORAL_DEMO_ROBOT",
                decision="WAIT",
                result_status="ARMED_WAITING",
                result_message="Nenhuma ordem foi enviada ao MT5.",
                provider="MT5_DEMO",
                real_order_enabled=False,
                mt5_order_send_enabled=True,
                audit_log=self._demo_robot_audit_rows(),
            ),
        )
        return self.last_demo_robot_status

    def disarm_demo_robot(
        self,
        pair: str = "TODOS",
        timeframe: str = "H1",
    ) -> DashboardDemoRobotViewModel:
        """Desarma o robo demo temporal."""
        self.mt5_demo_robot_service.enabled = False
        object.__setattr__(
            self,
            "last_demo_robot_status",
            DashboardDemoRobotViewModel(
                status="DISARMED",
                message="Robo demo desarmado. Nenhuma avaliacao automatica ativa.",
                selected_pair=pair,
                timeframe=timeframe,
                model="TEMPORAL_DEMO_ROBOT",
                decision="WAIT",
                result_status="DISARMED",
                result_message="Nenhuma ordem foi enviada ao MT5.",
                provider="MT5_DEMO_DISABLED",
                mt5_order_send_enabled=False,
                audit_log=self._demo_robot_audit_rows(),
            ),
        )
        return self.last_demo_robot_status

    from application.system_supervisor import serialized_weekly_close

    @serialized_weekly_close
    def close_all_demo_positions(
        self,
        reason: str = "WEEKLY_FRIDAY_CLOSE",
        *,
        exclude_symbols: tuple[str, ...] = (),
        cancel_pending: bool = False,
    ) -> dict[str, Any]:
        """Fecha todas as posicoes da conta MT5 Demo de forma auditavel."""
        if not self._mt5_demo_execution_enabled():
            return {
                "status": "DISABLED",
                "message": "Execucao MT5 Demo desabilitada; nenhuma posicao alterada.",
                "positions_found": 0,
                "closed": 0,
                "rejected": 0,
                "remaining": 0,
                "results": [],
            }
        self._enable_mt5_demo_provider()
        def positions_for_scheduled_close():
            positions = list(self.demo_robot_execution_service.list_open_positions() or [])
            positions = [p for p in positions if str(getattr(p, "symbol", "")).upper() not in exclude_symbols]
            if os.getenv("TRADERIA_ADDITIONAL_REAL_CONTROL"):
                magic = getattr(self.demo_robot_execution_service.provider, "magic", None)
                return [position for position in positions if magic is not None and getattr(position, "magic", None) == magic]
            return positions

        pending = {"remaining": 0, "cancelled": 0}
        if cancel_pending:
            pending = self.demo_robot_execution_service.provider.cancel_weekly_pending_orders(exclude_symbols=exclude_symbols)
        positions = positions_for_scheduled_close()
        results: list[dict[str, Any]] = []
        for position in positions:
            ticket = int(getattr(position, "ticket", 0) or 0)
            symbol = str(getattr(position, "symbol", "") or "").upper()
            volume = float(getattr(position, "volume", 0.0) or 0.0)
            position_type = int(getattr(position, "type", -1) or 0)
            side = "BUY" if position_type == 0 else "SELL" if position_type == 1 else "N/D"
            if ticket <= 0 or not symbol or volume <= 0.0 or side == "N/D":
                results.append(
                    {
                        "ticket": ticket,
                        "symbol": symbol or "N/D",
                        "accepted": False,
                        "status": "INVALID_POSITION",
                        "message": "Posicao MT5 sem ticket, simbolo, volume ou lado valido.",
                    }
                )
                continue
            response = self.demo_robot_execution_service.close_position(
                symbol=symbol,
                ticket=ticket,
                side=side,
                volume=volume,
                reason=str(reason or "WEEKLY_FRIDAY_CLOSE"),
            )
            results.append(
                {
                    "ticket": ticket,
                    "symbol": symbol,
                    "accepted": bool(getattr(response, "accepted", False)),
                    "status": str(getattr(response, "status", "N/D") or "N/D"),
                    "message": str(getattr(response, "message", "") or ""),
                }
            )
        remaining = len(positions_for_scheduled_close()) + int(pending.get("remaining", 0))
        closed = sum(bool(item["accepted"]) for item in results)
        rejected = len(results) - closed
        status = (
            "NO_POSITIONS"
            if not positions and remaining == 0
            else "CLOSED"
            if remaining == 0 and rejected == 0
            else "PARTIAL"
            if closed > 0
            else "BLOCKED"
        )
        return {
            "status": status,
            "message": (
                "Todas as posicoes MT5 Demo foram encerradas."
                if status == "CLOSED"
                else "Nenhuma posicao MT5 Demo estava aberta."
                if status == "NO_POSITIONS"
                else "Ainda existem posicoes abertas; o agendador tentara novamente."
            ),
            "positions_found": len(positions),
            "pending": pending,
            "closed": closed,
            "rejected": rejected,
            "remaining": remaining,
            "results": results,
        }

    def evaluate_armed_demo_robot_once(
        self,
        pair: str = "TODOS",
        timeframe: str = "H1",
    ) -> DashboardDemoRobotViewModel:
        """Avalia uma vez o robo armado e executa os gatilhos validos do lote.

        Os modelos diretos preservam o roteamento vigente. O M25, por ser um
        agregador, percorre no mesmo snapshot todas as fontes XAU prontas.
        """
        if not self.mt5_demo_robot_service.enabled:
            object.__setattr__(
                self,
                "last_demo_robot_status",
                DashboardDemoRobotViewModel(
                    status="NOT_ARMED",
                    message="Arme o robo demo antes de avaliar entradas.",
                    selected_pair=pair,
                    timeframe=timeframe,
                    model="TEMPORAL_DEMO_ROBOT",
                    decision="WAIT",
                    result_status="NOT_ARMED",
                    result_message="Nenhuma ordem foi enviada ao MT5.",
                    provider="MT5_DEMO_DISABLED",
                    mt5_order_send_enabled=False,
                    audit_log=self._demo_robot_audit_rows(),
                ),
            )
            return self.last_demo_robot_status
        if not self._mt5_demo_execution_enabled():
            self.mt5_demo_robot_service.enabled = False
            return self.arm_demo_robot(pair=pair, timeframe=timeframe)

        forex = self.get_mt5_forex_signals()
        rows = self._candidate_rows_for_demo_robot(forex, pair)
        if not rows:
            object.__setattr__(
                self,
                "last_demo_robot_status",
                DashboardDemoRobotViewModel(
                    status="NO_SIGNAL",
                    message="Nenhum par MT5 disponivel para o robo demo avaliar.",
                    selected_pair=pair,
                    timeframe=timeframe,
                    model="TEMPORAL_DEMO_ROBOT",
                    decision="WAIT",
                    result_status="NO_SIGNAL",
                    result_message="Nenhuma ordem foi enviada ao MT5.",
                    provider="MT5_DEMO",
                    mt5_order_send_enabled=True,
                    audit_log=self._demo_robot_audit_rows(),
                ),
            )
            return self.last_demo_robot_status

        research = self._mt5_research_source_for_reports()
        active_models = self._active_mt5_research_models_by_market(research)
        active_research_rows = self._active_mt5_research_rows_by_market(research)
        self._enable_mt5_demo_provider()
        self.mt5_demo_robot_service.execution_service = (
            self.demo_robot_execution_service
        )

        from application.model29_entry_sync import (
            GoldM7EntrySync, is_gold_m7, same_source_plan, pair_has_open_position,
            is_gold_channel_source, channel_source,
            original_plan_for_copy, pair_has_open_copy, RejectedGoldCopyRetry,
        )
        gold_m7_sync = GoldM7EntrySync()
        gold_m7_copy_sync = GoldM7EntrySync()
        rejected_copy_retry = RejectedGoldCopyRetry()
        last_waiting: DashboardDemoRobotViewModel | None = None
        last_model24_waiting: DashboardDemoRobotViewModel | None = None
        last_executed: DashboardDemoRobotViewModel | None = None
        from application.model30_learning import enabled as m30_enabled
        m30_mode = m30_enabled()
        basket_mode = self._mt5_model23_routing_enabled()
        basket29_mode = self._mt5_model29_routing_enabled()
        basket29_block = self._evaluate_model29_risk_gate(pair, timeframe)
        basket24_mode = self._mt5_model24_routing_enabled()
        basket25_mode = self._mt5_model25_routing_enabled()
        direct_mode = self._mt5_direct_routing_enabled()
        basket_block = self._evaluate_model23_risk_gate(pair, timeframe)
        if basket_block is not None and not basket29_mode and not m30_mode:
            return basket_block
        basket24_block = self._evaluate_model24_risk_gate(pair, timeframe)
        if basket24_block is not None:
            return basket24_block
        basket25_block = self._evaluate_model25_risk_gate(pair, timeframe)
        if basket25_block is not None:
            return basket25_block
        selected_models = tuple(dict.fromkeys((*self._mt5_operational_models_to_evaluate(), *(MT5_MODEL_23_SOURCE_MODEL_IDS if m30_mode else ()))))
        m24_candidate_added = False
        for source_row in rows:
            if basket_mode:
                basket_block = self._evaluate_model23_risk_gate(pair, timeframe)
                if basket_block is not None and not basket29_mode and not m30_mode:
                    return basket_block
            if basket29_mode:
                basket29_block = self._evaluate_model29_risk_gate(pair, timeframe)
            if basket24_mode:
                basket24_block = self._evaluate_model24_risk_gate(pair, timeframe)
                if basket24_block is not None:
                    return basket24_block
            if basket25_mode:
                basket25_block = self._evaluate_model25_risk_gate(pair, timeframe)
                if basket25_block is not None:
                    return basket25_block
            active_model = self._active_mt5_research_model_for_row(
                source_row,
                active_models,
                research,
            )
            row = self._to_view_model_mt5_forex_signal_row(
                source_row,
                active_model,
                self._active_mt5_research_row_for_source_row(
                    source_row,
                    active_research_rows,
                ),
            )
            plan = self._mt5_research_trade_plan_for_view_row(row)
            selected_models = tuple(dict.fromkeys((*self._mt5_operational_models_to_evaluate(), *(MT5_MODEL_23_SOURCE_MODEL_IDS if m30_mode else ()))))
            if (
                plan.status != "PLANO_VALIDO"
                and self._mt5_requires_valid_base_research_plan(
                    selected_models,
                    basket24_mode=basket24_mode,
                )
            ):
                last_waiting = self._demo_robot_view_model(
                    row=row,
                    status="AGUARDANDO_PLANO",
                    message=(
                        "Sinal direcional sem plano executavel do Research Lab. "
                        "Robo continua monitorando os demais pares."
                    ),
                    result_status=plan.status,
                    result_message=plan.reason,
                    entry_price=None,
                    stop=None,
                    target=None,
                    provider="MT5_DEMO",
                    mt5_order_send_enabled=True,
                    rejection_tree=self._demo_robot_rejection_tree(
                        row,
                        plan,
                        enabled=self.mt5_demo_robot_service.enabled,
                        mt5_order_send_enabled=True,
                    ),
                )
                continue
            model_candidates: list[tuple[str, DashboardMT5ForexSignalRowViewModel, MT5ResearchTradePlan]] = []
            entry_source_results: dict[
                tuple[str, str],
                tuple[DashboardMT5ForexSignalRowViewModel, MT5ResearchTradePlan],
            ] = {}
            for operational_model in selected_models:
                direct_models = set(
                    getattr(self, "mt5_selected_direct_operational_models", ()) or ()
                )
                routes = (
                    *(("DIRECT",) if direct_mode and operational_model in direct_models else ()),
                    *(("M23",) if basket_mode and basket_block is None and operational_model in self._mt5_operational_models_to_evaluate() and operational_model in MT5_MODEL_23_SOURCE_MODEL_IDS else ()),
                    *(("M30",) if m30_mode and operational_model in MT5_MODEL_23_SOURCE_MODEL_IDS else ()),
                    *(("M29",) if (basket_mode or (basket29_mode and basket29_block is None)) and operational_model in self._mt5_operational_models_to_evaluate() and operational_model in MT5_MODEL_29_SOURCE_MODEL_IDS else ()),
                    *(("M24",) if basket24_mode else ()),
                    *(("M25",) if basket25_mode and operational_model in MODEL_25_SOURCE_MODEL_IDS else ()),
                )
                for route in routes:
                    route_to_basket = route != "DIRECT"
                    if route == "M24":
                        if m24_candidate_added:
                            continue
                        m24_candidate_added = True
                        model_row, model_plan = self._mt5_model24_variant_from_source(
                            row,
                            plan,
                            source_operational_model=MT5_OPERATIONAL_MODEL_24,
                            source_ready=False,
                        )
                        if (
                            str(getattr(model_row, "decision", "") or "").upper()
                            in {"BUY", "SELL"}
                            and model_plan.status == "PLANO_VALIDO"
                        ):
                            model_candidates.append(
                                (MT5_OPERATIONAL_MODEL_24, model_row, model_plan)
                            )
                        else:
                            last_model24_waiting = self._demo_robot_view_model(
                                row=model_row,
                                status="ARMED_WAITING",
                                message=(
                                    "M24 aquecido e monitorando a janela deslizante "
                                    "XAUUSD/M5."
                                ),
                                result_status=model_plan.status,
                                result_message=model_plan.reason,
                                entry_price=model_plan.entry_price,
                                stop=model_plan.stop,
                                target=model_plan.target,
                                provider="MT5_DEMO",
                                mt5_order_send_enabled=True,
                                rejection_tree=self._demo_robot_rejection_tree(
                                    model_row,
                                    model_plan,
                                    enabled=self.mt5_demo_robot_service.enabled,
                                    mt5_order_send_enabled=True,
                                    result_status=model_plan.status,
                                    result_message=model_plan.reason,
                                ),
                            )
                        continue
                    if operational_model == MT5_OPERATIONAL_MODEL_26:
                        route_plans = self._mt5_model26_smart_money_plans(row, plan)
                        for route_row, route_plan in route_plans:
                            if route == "M23":
                                basket_model = model23_variant_id(operational_model)
                                route_row, route_plan = (
                                    self._mt5_model23_variant_from_source(
                                        route_row,
                                        route_plan,
                                        source_operational_model=operational_model,
                                    )
                                )
                                model_candidates.append(
                                    (basket_model, route_row, route_plan)
                                )
                            elif route == "M30":
                                candidate = self._mt5_model30_variant_from_source(route_row, route_plan, source_operational_model=operational_model)
                                if candidate is not None:
                                    model_candidates.append(candidate)
                            elif route == "DIRECT":
                                model_candidates.append(
                                    (operational_model, route_row, route_plan)
                                )
                        continue
                    if operational_model == MT5_OPERATIONAL_MODEL_27:
                        for route_row, route_plan in self._mt5_model27_mirror_plans(
                            row,
                            plan,
                        ):
                            if route == "DIRECT":
                                model_candidates.append(
                                    (operational_model, route_row, route_plan)
                                )
                        continue
                    source_model = dynamic_exit_source_model(operational_model)
                    if source_model is None:
                        cache_route = (
                            "M23_M29_SYNC"
                            if operational_model == MT5_OPERATIONAL_MODEL_7
                            and str(row.pair).upper() == "XAUUSD"
                            and route in {"M23", "M29", "M30"}
                            else route
                        )
                        cache_key = (operational_model, cache_route)
                        source_result = entry_source_results.get(cache_key)
                        if source_result is None and route == "M30":
                            source_result = entry_source_results.get((operational_model, "M23"))
                        if source_result is None:
                            source_result = self._mt5_apply_operational_model(
                                row,
                                plan,
                                operational_model=operational_model,
                                allow_demo_forward_override=route_to_basket,
                            )
                            entry_source_results[cache_key] = source_result
                        model_row, model_plan = source_result
                    else:
                        cache_key = (source_model, route)
                        source_result = entry_source_results.get(cache_key)
                        if source_result is None:
                            source_result = self._mt5_apply_operational_model(
                                row,
                                plan,
                                operational_model=source_model,
                                allow_demo_forward_override=route_to_basket,
                            )
                            entry_source_results[cache_key] = source_result
                        model_row, model_plan = self._mt5_dynamic_exit_variant_from_source(
                            *source_result,
                            operational_model=operational_model,
                        )
                    self._record_m7_execution_diagnostic("source", operational_model, model_row, model_plan)
                    source_ready = (
                        str(getattr(model_row, "decision", "") or "").upper()
                        in {"BUY", "SELL"}
                        and model_plan.status == "PLANO_VALIDO"
                    )
                    if route != "M24" and not source_ready:
                        continue
                    if route == "M23":
                        basket_model = model23_variant_id(operational_model)
                        model_row, model_plan = self._mt5_model23_variant_from_source(
                            model_row,
                            model_plan,
                            source_operational_model=operational_model,
                        )
                        self.lab_operational_decision_cache[(basket_model, str(model_row.pair))] = {
                            "Fonte": str(operational_model), "Par": str(model_row.pair),
                            "Direcao": str(model_plan.direction), "Status": str(model_plan.status),
                            "Entrada": model_plan.entry_price, "Stop": model_plan.stop,
                            "Alvo": model_plan.target, "Modo M7": "Normal",
                            "Motivo": str(model_plan.reason),
                            "Atualizado": datetime.now(timezone.utc).isoformat(),
                        }
                        self._record_m7_execution_diagnostic("basket", operational_model, model_row, model_plan)
                        if not (
                            str(getattr(model_row, "decision", "") or "").upper()
                            in {"BUY", "SELL"}
                            and model_plan.status == "PLANO_VALIDO"
                        ):
                            continue
                        model_candidates.append((basket_model, model_row, model_plan))
                    elif route == "M30":
                        candidate = self._mt5_model30_variant_from_source(model_row, model_plan, source_operational_model=operational_model)
                        if candidate is not None:
                            model_candidates.append(candidate)
                    elif route == "M29":
                        basket_model = model29_variant_id(operational_model)
                        model_row, model_plan = self._mt5_model29_variant_from_source(
                            model_row, model_plan, source_operational_model=operational_model,
                        )
                        self.lab_operational_decision_cache[(basket_model, str(model_row.pair))] = {
                            "Fonte": str(operational_model), "Par": str(model_row.pair),
                            "Direcao": str(model_plan.direction), "Status": str(model_plan.status),
                            "Entrada": model_plan.entry_price, "Stop": model_plan.stop,
                            "Alvo": model_plan.target,
                            "Modo M7": dict(model_plan.stop_management_parameters or {}).get("m29_m7_mode", "Nao se aplica"),
                            "Motivo": str(model_plan.reason),
                            "Atualizado": datetime.now(timezone.utc).isoformat(),
                        }
                        if model_row.decision not in {"BUY", "SELL"} or model_plan.status != "PLANO_VALIDO":
                            continue
                        if basket29_mode and basket29_block is None:
                            model_candidates.append((basket_model, model_row, model_plan))
                        if basket_mode:
                            from application.model23_m29_copy import copy_m29_signal
                            copied = copy_m29_signal(basket_model, model_row, model_plan)
                            if copied is not None:
                                model_candidates.append(copied)
                                copy_model, copy_row, copy_plan = copied
                                self.lab_operational_decision_cache[(copy_model + "_" + str(copy_plan.stop_management_parameters["m23_m29_origin_source"]), str(copy_row.pair))] = {
                                    "Fonte": "M29 <- " + str(copy_plan.stop_management_parameters["m23_m29_origin_source"]),
                                    "Par": str(copy_row.pair), "Direcao": str(copy_plan.direction),
                                    "Status": str(copy_plan.status), "Entrada": copy_plan.entry_price,
                                    "Stop": copy_plan.stop, "Alvo": copy_plan.target,
                                    "Modo M7": copy_plan.stop_management_parameters["m23_m29_mode"],
                                    "Motivo": copy_plan.reason, "Atualizado": datetime.now(timezone.utc).isoformat(),
                                }
                    elif route == "M25":
                        basket_model = model25_variant_id(operational_model)
                        model_row, model_plan = self._mt5_model25_variant_from_source(
                            model_row,
                            model_plan,
                            source_operational_model=operational_model,
                        )
                        if not (
                            str(getattr(model_row, "decision", "") or "").upper()
                            in {"BUY", "SELL"}
                            and model_plan.status == "PLANO_VALIDO"
                        ):
                            continue
                        model_candidates.append((basket_model, model_row, model_plan))
                    else:
                        model_candidates.append(
                            (operational_model, model_row, model_plan)
                        )
            if self._mt5_multi_model_selection_active():
                model_candidates = self._ordered_demo_model_candidates_per_pair(
                    model_candidates,
                )
            if not model_candidates:
                if plan.status != "PLANO_VALIDO":
                    last_waiting = self._demo_robot_view_model(
                        row=row,
                        status="AGUARDANDO_PLANO",
                        message=(
                            "Sinal direcional sem plano executavel. Robo continua "
                            "monitorando os demais modelos e pares."
                        ),
                        result_status=plan.status,
                        result_message=plan.reason,
                        entry_price=None,
                        stop=None,
                        target=None,
                        provider="MT5_DEMO",
                        mt5_order_send_enabled=True,
                        rejection_tree=self._demo_robot_rejection_tree(
                            row,
                            plan,
                            enabled=self.mt5_demo_robot_service.enabled,
                            mt5_order_send_enabled=True,
                        ),
                    )
                    continue
                last_waiting = self._demo_robot_view_model(
                    row=row,
                    status="ARMED_WAITING",
                    message=(
                        "Robo demo armado; nenhum modelo operacional com BUY/SELL "
                        "executavel para este par no candle atual."
                    ),
                    result_status="NO_MODEL_READY",
                    result_message="Modelos operacionais sem plano executavel.",
                    entry_price=plan.entry_price,
                    stop=plan.stop,
                    target=plan.target,
                    provider="MT5_DEMO",
                    mt5_order_send_enabled=True,
                    rejection_tree=self._demo_robot_rejection_tree(
                        row,
                        plan,
                        enabled=self.mt5_demo_robot_service.enabled,
                        mt5_order_send_enabled=True,
                    ),
                )
                continue
            for operational_model, model_row, model_plan in model_candidates:
                candidate_is_m23 = is_model23(operational_model)
                candidate_is_m29 = is_model29(operational_model)
                candidate_is_m24 = is_model24(operational_model)
                candidate_is_m25 = is_model25(operational_model)
                if candidate_is_m23:
                    basket_block = self._evaluate_model23_risk_gate(pair, timeframe)
                    if basket_block is not None:
                        if not basket29_mode and not m30_mode:
                            return basket_block
                        continue
                if candidate_is_m29:
                    basket29_block = self._evaluate_model29_risk_gate(pair, timeframe)
                    if basket29_block is not None:
                        last_waiting = basket29_block
                        continue
                model_candle_time = str(
                    getattr(model_row, "theoretical_entry_candle", "") or ""
                ).strip()
                signal_candle_time = (
                    model_candle_time
                    if model_candle_time.upper() not in {"", "N/D", "NONE"}
                    else str(getattr(source_row, "last_candle_time", "") or "")
                )
                if candidate_is_m23 and is_gold_channel_source(model_plan):
                    paired = False
                    for other_model, other_row, other_plan in model_candidates:
                        other_candle = str(getattr(other_row, "theoretical_entry_candle", "") or "").strip()
                        if other_candle.upper() in {"", "N/D", "NONE"}:
                            other_candle = str(getattr(source_row, "last_candle_time", "") or "")
                        if other_model == MT5_OPERATIONAL_MODEL_23 + "_SOURCE_M29" and same_source_plan(model_plan, signal_candle_time, original_plan_for_copy(other_plan), other_candle):
                            paired = True
                            break
                    reason = ""  # Original M23 stays eligible when reinforcement is suspended.
                    if paired:
                        try:
                            occupied = pair_has_open_copy(self.demo_robot_execution_service.list_open_positions(), channel_source(model_plan))
                            reason = f"Aguardando encerrar ambas as posicoes M23/M29 {channel_source(model_plan)} ouro." if occupied else ""
                        except (OSError, RuntimeError, TypeError, ValueError) as exc:
                            reason = "Nao foi possivel confirmar ambas as cestas sem posicao: " + str(exc)
                    if reason:
                        last_waiting = self._demo_robot_view_model(
                            row=model_row, status="ARMED_WAITING",
                            message=f"M23/M29 {channel_source(model_plan)} ouro aguardam entrada conjunta.",
                            result_status="M23_M29_WAITING_PAIR", result_message=reason,
                            entry_price=model_plan.entry_price, stop=model_plan.stop,
                            target=model_plan.target, provider="MT5_DEMO", mt5_order_send_enabled=True,
                        )
                        continue
                if candidate_is_m23:
                    entry_allowed, entry_gate_reason = model23_entry_gate(
                        signal_candle_time
                    )
                    if not entry_allowed:
                        last_waiting = self._demo_robot_view_model(
                            row=model_row,
                            status="ARMED_WAITING",
                            message="M23 aguardando sinal novo apos zeragem completa.",
                            result_status="M23_ROUND_GATE",
                            result_message=entry_gate_reason,
                            entry_price=model_plan.entry_price,
                            stop=model_plan.stop,
                            target=model_plan.target,
                            provider="MT5_DEMO",
                            mt5_order_send_enabled=True,
                            rejection_tree=self._demo_robot_rejection_tree(
                                model_row,
                                model_plan,
                                enabled=self.mt5_demo_robot_service.enabled,
                                mt5_order_send_enabled=True,
                                result_status="M23_ROUND_GATE",
                                result_message=entry_gate_reason,
                            ),
                        )
                        continue
                if candidate_is_m29:
                    entry_allowed, entry_gate_reason = model29_entry_gate(signal_candle_time)
                    if not entry_allowed:
                        last_waiting = self._demo_robot_view_model(
                            row=model_row, status="ARMED_WAITING",
                            message="M29 aguardando sinal novo apos zeragem completa.",
                            result_status="M29_ROUND_GATE", result_message=entry_gate_reason,
                            entry_price=model_plan.entry_price, stop=model_plan.stop,
                            target=model_plan.target, provider="MT5_DEMO",
                            mt5_order_send_enabled=True,
                        )
                        continue
                if (operational_model == MT5_OPERATIONAL_MODEL_23 + "_SOURCE_M29"
                        and is_gold_channel_source(original_plan_for_copy(model_plan))):
                    original_ticket = gold_m7_copy_sync.claim(original_plan_for_copy(model_plan), signal_candle_time)
                    if original_ticket is None:
                        try:
                            original_ticket = rejected_copy_retry.claim(
                                self.demo_robot_execution_service.provider, model_plan, signal_candle_time)
                        except Exception:
                            original_ticket = None
                    if original_ticket is None:
                        last_waiting = self._demo_robot_view_model(
                            row=model_row, status="ARMED_WAITING", message="Copia M29 no M23 aguarda entrada original confirmada.",
                            result_status="M23_M29_WAITING_PAIR", result_message="Sem confirmacao da fonte original no mesmo ciclo; aguarda ambas as posicoes encerrarem.",
                            entry_price=model_plan.entry_price, stop=model_plan.stop, target=model_plan.target,
                            provider="MT5_DEMO", mt5_order_send_enabled=True)
                        continue
                    model_plan = replace(model_plan, stop_management_parameters={
                        **model_plan.stop_management_parameters, "m23_m29_pair_original_ticket": str(original_ticket)})
                if candidate_is_m29 and is_gold_channel_source(model_plan):
                    source_ticket = gold_m7_sync.claim(model_plan, signal_candle_time)
                    if source_ticket is None:
                        last_waiting = self._demo_robot_view_model(
                            row=model_row, status="ARMED_WAITING",
                            message=f"M29 {channel_source(model_plan)} ouro aguarda nova ordem M23 confirmada do mesmo sinal.",
                            result_status="M29_WAITING_M23_CONFIRMATION",
                            result_message="Sem confirmacao M23 neste ciclo para o mesmo candle e plano; nenhuma entrada M29 enviada.",
                            entry_price=model_plan.entry_price, stop=model_plan.stop,
                            target=model_plan.target, provider="MT5_DEMO",
                            mt5_order_send_enabled=True,
                        )
                        continue
                    parameters = dict(model_plan.stop_management_parameters or {})
                    parameters.update(m29_sync_m23_ticket=source_ticket,
                                      m29_sync_signal_candle=signal_candle_time,
                                      m29_sync_policy="SAME_CYCLE_CONFIRMED_M23_M7_XAU")
                    model_plan = replace(model_plan, stop_management_parameters=parameters)
                if candidate_is_m24:
                    basket24_block = self._evaluate_model24_risk_gate(pair, timeframe)
                    if basket24_block is not None:
                        return basket24_block
                if candidate_is_m25:
                    basket25_block = self._evaluate_model25_risk_gate(pair, timeframe)
                    if basket25_block is not None:
                        return basket25_block
                time_context = self.forex_time_layer.classify(
                    model_row.pair,
                    (
                        signal_candle_time
                        if candidate_is_m24 or candidate_is_m25
                        else str(getattr(source_row, "last_candle_time", ""))
                    ),
                    server_timestamp=self._mt5_server_timestamp(model_row.pair),
                    allow_static_rollover=False,
                )
                signal = self._mt5_demo_signal_from_view_row(
                    model_row,
                    candle_time=signal_candle_time,
                    time_context=time_context,
                    operational_model=operational_model,
                )
                robot_plan = self._to_mt5_demo_trade_plan(
                    model_row,
                    model_plan,
                    operational_model=operational_model,
                )
                if operational_model == MT5_OPERATIONAL_MODEL_28:
                    context_sync = self._model28_entry_context_check(model_row.pair, model_plan)
                    if not context_sync.ready:
                        last_waiting = self._demo_robot_view_model(
                            row=model_row, status="ARMED_WAITING",
                            message="M28 aguardando dados sincronizados antes do envio.",
                            result_status="M28_CONTEXT_WAITING",
                            result_message=context_sync.reason,
                            entry_price=None, stop=None, target=None,
                            provider="MT5_DEMO", mt5_order_send_enabled=True,
                        )
                        continue
                result = self.mt5_demo_robot_service.evaluate_once(signal, robot_plan)
                if (operational_model == MT5_OPERATIONAL_MODEL_23 + "_SOURCE_M29"
                        and (model_plan.stop_management_parameters or {}).get("m23_m29_pair_original_ticket")):
                    try:
                        rejected_copy_retry.remember(self.demo_robot_execution_service.provider, model_plan, signal_candle_time, result)
                    except Exception:
                        # No verified retry permission is safer than an inferred admission.
                        pass
                self._record_m7_execution_diagnostic("executor", "MODELO_7_TRACE" if operational_model.endswith("_SOURCE_M7") else operational_model, model_row, model_plan, result)
                if result.status in {"EXECUTED", "REJECTED"}:
                    status_view = self._demo_robot_view_model(
                        row=model_row,
                        status=result.status,
                        message=result.message,
                        result_status=(
                            result.execution_result.status
                            if result.execution_result is not None
                            else result.status
                        ),
                        result_message=(
                            result.execution_result.message
                            if result.execution_result is not None
                            else result.message
                        ),
                        entry_price=model_plan.entry_price,
                        stop=model_plan.stop,
                        target=model_plan.target,
                        provider="MT5_DEMO",
                        mt5_order_send_enabled=True,
                        rejection_tree=self._demo_robot_rejection_tree(
                            model_row,
                            model_plan,
                            enabled=self.mt5_demo_robot_service.enabled,
                            mt5_order_send_enabled=True,
                            time_context=time_context,
                            result_status=(
                                result.execution_result.status
                                if result.execution_result is not None
                                else result.status
                            ),
                            result_message=(
                                result.execution_result.message
                                if result.execution_result is not None
                                else result.message
                            ),
                        ),
                    )
                    object.__setattr__(self, "last_demo_robot_status", status_view)
                    self._append_demo_robot_visual_signal(status_view)
                    if candidate_is_m29 and result.status == "EXECUTED":
                        self._evaluate_model29_risk_gate(pair, timeframe)
                        last_executed = status_view
                        continue
                    if candidate_is_m23 and result.status == "EXECUTED":
                        # O M23 pode receber muitos sinais independentes no
                        # mesmo lote. Reavaliar a cesta depois de cada aceite
                        # confirma o Full Exit antes da proxima exposicao.
                        basket_after_entry = self._evaluate_model23_risk_gate(
                            pair,
                            timeframe,
                        )
                        if basket_after_entry is None:
                            gold_m7_sync.record(operational_model, model_plan, signal_candle_time, result)
                            gold_m7_copy_sync.record(operational_model, model_plan, signal_candle_time, result)
                        if basket_after_entry is not None and not basket29_mode and not m30_mode:
                            return basket_after_entry
                        # A defesa financeira ja observou a nova exposicao.
                        # Continuar o lote permite enviar todos os sinais M23
                        # independentes que estiverem prontos neste ciclo.
                        last_executed = status_view
                        continue
                    if candidate_is_m24 and result.status == "EXECUTED":
                        parameters = dict(model_plan.stop_management_parameters or {})
                        accepted_role = str(
                            parameters.get("m24_entry_role") or ""
                        ).upper()
                        accepted_order_type = str(
                            parameters.get("active_entry_order_type") or ""
                        ).upper()
                        if accepted_role == "INITIAL" and accepted_order_type == "MARKET":
                            mark_model24_market_entry_accepted(
                                parameters.get("source_operational_model"),
                                model_plan.direction,
                                signal_candle_time,
                            )
                            mark_model24_initial_target_armed(
                                parameters.get("source_operational_model"),
                                model_plan.direction,
                                model_plan.target,
                                parameters.get("m24_structural_target_time"),
                                signal_candle_time,
                            )
                        elif (
                            accepted_role == "CONTINUATION"
                            and accepted_order_type in {"BUY_STOP", "SELL_STOP"}
                        ):
                            mark_model24_continuation_accepted(
                                parameters.get("source_operational_model"),
                                model_plan.direction,
                                signal_candle_time,
                            )
                        basket24_after_entry = self._evaluate_model24_risk_gate(
                            pair,
                            timeframe,
                        )
                        if basket24_after_entry is not None:
                            return basket24_after_entry
                        return status_view
                    if candidate_is_m25:
                        if result.status == "EXECUTED":
                            basket25_after_entry = self._evaluate_model25_risk_gate(
                                pair,
                                timeframe,
                            )
                            if basket25_after_entry is not None:
                                return basket25_after_entry
                            last_executed = status_view
                        else:
                            last_waiting = status_view
                        # Todos os candidatos M25 deste lote foram calculados
                        # com o mesmo snapshot. Nao adiar as demais fontes para
                        # o proximo ciclo, pois o preco pode cruzar o gatilho
                        # pendente durante essa espera.
                        continue
                    if not self._mt5_multi_model_selection_active():
                        return status_view
                    last_executed = status_view
                    continue
                last_waiting = self._demo_robot_view_model(
                    row=model_row,
                    status="ARMED_WAITING",
                    message=(
                        "Robo demo armado e aguardando novo gatilho valido do "
                        "Research Lab."
                    ),
                    result_status=result.status,
                    result_message=result.message,
                    entry_price=model_plan.entry_price,
                    stop=model_plan.stop,
                    target=model_plan.target,
                    provider="MT5_DEMO",
                    mt5_order_send_enabled=True,
                    rejection_tree=self._demo_robot_rejection_tree(
                        model_row,
                        model_plan,
                        enabled=self.mt5_demo_robot_service.enabled,
                        mt5_order_send_enabled=True,
                        time_context=time_context,
                        result_status=result.status,
                        result_message=result.message,
                    ),
                )
                if candidate_is_m24:
                    last_model24_waiting = last_waiting
            if last_executed is not None:
                continue

        default_waiting = DashboardDemoRobotViewModel(
                status="ARMED_WAITING",
                message="Robo demo armado e sem gatilho valido no momento.",
                selected_pair=pair,
                timeframe=timeframe,
                model="TEMPORAL_DEMO_ROBOT",
                decision="WAIT",
                result_status="ARMED_WAITING",
                result_message="Nenhuma ordem foi enviada ao MT5.",
                provider="MT5_DEMO",
                mt5_order_send_enabled=True,
                audit_log=self._demo_robot_audit_rows(),
            )
        object.__setattr__(
            self,
            "last_demo_robot_status",
            self._preferred_demo_cycle_status(
                last_executed=last_executed,
                last_model24_waiting=last_model24_waiting,
                last_waiting=last_waiting,
                default_waiting=default_waiting,
            ),
        )
        return self.last_demo_robot_status

    @staticmethod
    def _preferred_demo_cycle_status(
        *,
        last_executed: DashboardDemoRobotViewModel | None,
        last_model24_waiting: DashboardDemoRobotViewModel | None,
        last_waiting: DashboardDemoRobotViewModel | None,
        default_waiting: DashboardDemoRobotViewModel,
    ) -> DashboardDemoRobotViewModel:
        """Preserva o diagnostico M24 em vez do ultimo WAIT generico do lote."""
        return (
            last_executed
            or last_model24_waiting
            or last_waiting
            or default_waiting
        )

    @staticmethod
    def _mt5_requires_valid_base_research_plan(
        selected_models: tuple[str, ...] | list[str],
        *,
        basket24_mode: bool,
    ) -> bool:
        """M24 materializa o proprio plano e nao depende do plano-base H1."""
        if basket24_mode:
            return False
        override_models = (
            MT5_LAB_OPERATIONAL_MODELS
            | MT5_SCOPED_M1_OPERATIONAL_MODELS
            | MT5_DYNAMIC_EXIT_OPERATIONAL_MODELS
            | MT5_CUSTOM_OPERATIONAL_MODELS
            | {MT5_OPERATIONAL_MODEL_25}
        )
        return not any(model in override_models for model in selected_models)

    def _mt5_demo_signal_from_view_row(
        self,
        row: DashboardMT5ForexSignalRowViewModel,
        *,
        candle_time: str,
        time_context: object,
        operational_model: str | None = None,
    ) -> MT5DemoRobotSignal:
        configuration = self.configuration_service.get_configuration_data()
        session_filter_enabled = bool(
            getattr(configuration, "forex_session_filter_enabled", True)
        )
        temporal_blocked = bool(getattr(time_context, "temporal_blocked", False))
        temporal_status = str(getattr(time_context, "temporal_status", "N/D"))
        hard_temporal_block = temporal_status.upper() in {
            "FIM_DE_SEMANA_BLOQUEADO",
            "DOMINGO_ABERTURA_BLOQUEADO",
            "SEXTA_FINAL_BLOQUEADO",
            "ROLLOVER_BLOQUEADO",
            "ROLLOVER_SERVIDOR_MT5_BLOQUEADO",
        }
        temporal_blocking_enabled = bool(
            temporal_blocked and (session_filter_enabled or hard_temporal_block)
        )
        route_parameters = dict(row.lab_parameters or {})
        return MT5DemoRobotSignal(
            symbol=row.pair,
            timeframe=row.timeframe,
            candle_time=candle_time,
            decision=row.decision,
            confidence=row.confidence,
            active_model=row.active_model,
            reason=row.reason,
            entry_route=str(
                route_parameters.get("active_signal_kind") or "DEFAULT"
            ).upper(),
            setup_id=str(route_parameters.get("setup_id") or ""),
            operational_model=str(
                operational_model or self.get_mt5_operational_model()
            ).upper(),
            alpha_id=row.lab_alpha_id,
            alpha_version=row.lab_alpha_version,
            technical_score=row.confidence,
            historical_confirmation=row.lab_confidence,
            temporal_blocked=temporal_blocked,
            temporal_status=temporal_status,
            temporal_reason=str(getattr(time_context, "temporal_reason", "")),
            session_filter_enabled=session_filter_enabled,
            session_filter_result=(
                "SAFETY_BLOCKED"
                if hard_temporal_block and temporal_blocked
                else "BLOCKED"
                if session_filter_enabled and temporal_blocked
                else ("ALLOWED" if session_filter_enabled else "IGNORED")
            ),
            session_filter_reason=str(getattr(time_context, "temporal_reason", "")),
            forex_session=str(getattr(time_context, "session_label", "N/D")),
            forex_session_open=not temporal_blocking_enabled,
            timestamp_utc=str(getattr(time_context, "timestamp_utc", "N/D")),
            timestamp_brt=str(getattr(time_context, "timestamp_brt", "N/D")),
            weekday=str(getattr(time_context, "weekday", "N/D")),
            is_rollover=bool(getattr(time_context, "is_rollover_window", False)),
            is_london_ny_overlap=bool(
                getattr(time_context, "is_london_ny_overlap", False)
            ),
            is_sunday_open=bool(getattr(time_context, "is_sunday_open", False)),
            is_friday_late=bool(getattr(time_context, "is_friday_late", False)),
            macro_event_blocked=False,
            macro_event_reason="Calendario macroeconomico nao configurado.",
            entry_filter_blocked=str(row.entry_filter_status).upper() != "OK",
            entry_filter_status=row.entry_filter_status,
            entry_filter_reason=row.entry_filter_reason,
            entry_filter_parameter=row.entry_filter_parameter,
            entry_filter_reading=row.entry_filter_reading,
            last_price=row.last_price,
            trend=row.trend,
            momentum=row.momentum,
            volatility=row.volatility,
            rsi=row.rsi,
            short_average=row.short_average,
            long_average=row.long_average,
            mid_average=row.mid_average,
            ema_fast=row.ema_fast,
            ema_mid=row.ema_mid,
            ema_slow=row.ema_slow,
            atr=row.atr,
            support=row.support,
            resistance=row.resistance,
            swing_high=row.swing_high,
            swing_low=row.swing_low,
        )

    def run_online_demo_robot_cycle(
        self,
        pair: str = "TODOS",
        timeframe: str = "H1",
    ) -> DashboardDemoRobotViewModel:
        """Atualiza MT5 e avalia o robo armado em um ciclo online."""
        observe_gold = False
        try:
            from application.model30_learning import enabled as m30_enabled
            self.lab_operational_decision_cache.clear()
            if self.mt5_demo_robot_service.enabled and self._mt5_demo_execution_enabled():
                self._enable_mt5_demo_provider()
                observe_gold = True
                cancel_reinforcements = getattr(self.demo_robot_execution_service.provider,
                                                 "cancel_downtrend_reinforcement_pending", None)
                if callable(cancel_reinforcements):
                    try:
                        cancel_reinforcements()
                    except Exception as exc:
                        object.__setattr__(self, "reinforcement_pending_error", str(exc)[:200])
                basket_block = self._evaluate_model23_risk_gate(pair, timeframe)
                if basket_block is not None and not self._mt5_model29_routing_enabled() and not m30_enabled():
                    return basket_block
                basket29_block = self._evaluate_model29_risk_gate(pair, timeframe)
                if basket29_block is not None and not self._mt5_model23_routing_enabled() and not self._mt5_direct_routing_enabled():
                    return basket29_block
                basket24_block = self._evaluate_model24_risk_gate(pair, timeframe)
                if basket24_block is not None:
                    return basket24_block
                basket25_block = self._evaluate_model25_risk_gate(pair, timeframe)
                if basket25_block is not None:
                    return basket25_block
                self.load_mt5_forex_signals(timeframe=timeframe)
            if str(pair or "TODOS").upper() in {"TODOS", "ALL"}:
                return self.run_demo_robot_for_all(timeframe=timeframe)
            return self.evaluate_armed_demo_robot_once(pair=pair, timeframe=timeframe)
        finally:
            # Observe closed M5 even when no entry candidate survives the cycle.
            # Run after risk/exit handling, and never let telemetry stop that work.
            from application.demo_gold_volatility import periodic_check
            try:
                if observe_gold:
                    periodic_check(self.demo_robot_execution_service.provider)
            except Exception as exc:
                object.__setattr__(self, "gold_volatility_periodic_error", str(exc)[:300])


    def _evaluate_model23_risk_gate(
        self,
        pair: str,
        timeframe: str,
    ) -> DashboardDemoRobotViewModel | None:
        """Prioriza a defesa financeira M23 antes de candles e novas entradas."""
        try:
            from application.model30_learning import manage_basket
            manage_basket(self.demo_robot_execution_service)
        except Exception as exc:
            object.__setattr__(self, "model30_risk_error", str(exc)[:300])
        if not self._mt5_model23_routing_enabled():
            return None
        try:
            snapshot = Model23BasketManager(
                execution_service=self.demo_robot_execution_service,
            ).evaluate_once()
        except (OSError, RuntimeError, TypeError, ValueError) as exc:
            blocked = DashboardDemoRobotViewModel(
                status="M23_RISK_READ_BLOCKED",
                message=(
                    "M23 bloqueado: nao foi possivel confirmar o resultado "
                    "financeiro atual da cesta no MT5."
                ),
                selected_pair=pair,
                timeframe=timeframe,
                model=MT5_OPERATIONAL_MODEL_23,
                decision="WAIT",
                result_status="M23_RISK_READ_ERROR",
                result_message=str(exc),
                provider="MT5_DEMO",
                mt5_order_send_enabled=False,
                audit_log=self._demo_robot_audit_rows(),
            )
            object.__setattr__(self, "last_demo_robot_status", blocked)
            return blocked
        if snapshot.status not in {"CLOSING", "EXIT_SUBMITTED", "EXIT_PARTIAL"}:
            return None
        blocked = DashboardDemoRobotViewModel(
            status=snapshot.status,
            message="M23 zerando a cesta; novas entradas permanecem bloqueadas.",
            selected_pair=pair,
            timeframe=timeframe,
            model=MT5_OPERATIONAL_MODEL_23,
            decision="WAIT",
            result_status=snapshot.exit_reason or snapshot.status,
            result_message=(
                f"Fechados neste ciclo: {snapshot.closed}; "
                f"rejeitados: {snapshot.rejected}; "
                f"a confirmar no MT5: {snapshot.positions}."
            ),
            provider="MT5_DEMO",
            mt5_order_send_enabled=False,
            audit_log=self._demo_robot_audit_rows(),
        )
        object.__setattr__(self, "last_demo_robot_status", blocked)
        return blocked

    def _evaluate_model24_risk_gate(
        self,
        pair: str,
        timeframe: str,
    ) -> DashboardDemoRobotViewModel | None:
        """Executa a defesa financeira da cesta M24 antes de novas entradas."""
        if not self._mt5_model24_routing_enabled():
            return None
        try:
            snapshot = Model24BasketManager(
                execution_service=self.demo_robot_execution_service,
            ).evaluate_once()
        except (OSError, RuntimeError, TypeError, ValueError) as exc:
            blocked = DashboardDemoRobotViewModel(
                status="M24_RISK_READ_BLOCKED",
                message="M24 bloqueado: resultado financeiro da cesta indisponivel.",
                selected_pair=pair,
                timeframe=timeframe,
                model=MT5_OPERATIONAL_MODEL_24,
                decision="WAIT",
                result_status="M24_RISK_READ_ERROR",
                result_message=str(exc),
                provider="MT5_DEMO",
                mt5_order_send_enabled=False,
                audit_log=self._demo_robot_audit_rows(),
            )
            object.__setattr__(self, "last_demo_robot_status", blocked)
            return blocked
        if snapshot.status not in {"EXIT_SUBMITTED", "EXIT_PARTIAL"}:
            return None
        blocked = DashboardDemoRobotViewModel(
            status=snapshot.status,
            message="M24 zerando a cesta; novas entradas estao bloqueadas.",
            selected_pair=pair,
            timeframe=timeframe,
            model=MT5_OPERATIONAL_MODEL_24,
            decision="WAIT",
            result_status=snapshot.exit_reason or snapshot.status,
            result_message=(
                f"Fechados: {snapshot.closed}; rejeitados: {snapshot.rejected}; "
                f"posicoes avaliadas: {snapshot.positions}."
            ),
            provider="MT5_DEMO",
            mt5_order_send_enabled=False,
            audit_log=self._demo_robot_audit_rows(),
        )
        object.__setattr__(self, "last_demo_robot_status", blocked)
        return blocked

    def _evaluate_model25_risk_gate(
        self,
        pair: str,
        timeframe: str,
    ) -> DashboardDemoRobotViewModel | None:
        """Executa a defesa financeira exclusiva da cesta M25."""
        if not self._mt5_model25_routing_enabled():
            return None
        try:
            snapshot = Model25BasketManager(
                execution_service=self.demo_robot_execution_service,
            ).evaluate_once()
        except (OSError, RuntimeError, TypeError, ValueError) as exc:
            blocked = DashboardDemoRobotViewModel(
                status="M25_RISK_READ_BLOCKED",
                message="M25 bloqueado: resultado financeiro da cesta indisponivel.",
                selected_pair=pair,
                timeframe=timeframe,
                model=MT5_OPERATIONAL_MODEL_25,
                decision="WAIT",
                result_status="M25_RISK_READ_ERROR",
                result_message=str(exc),
                provider="MT5_DEMO",
                mt5_order_send_enabled=False,
                audit_log=self._demo_robot_audit_rows(),
            )
            object.__setattr__(self, "last_demo_robot_status", blocked)
            return blocked
        if snapshot.status not in {"EXIT_SUBMITTED", "EXIT_PARTIAL"}:
            return None
        blocked = DashboardDemoRobotViewModel(
            status=snapshot.status,
            message="M25 zerando a cesta; novas entradas estao bloqueadas.",
            selected_pair=pair,
            timeframe=timeframe,
            model=MT5_OPERATIONAL_MODEL_25,
            decision="WAIT",
            result_status=snapshot.exit_reason or snapshot.status,
            result_message=(
                f"Fechados: {snapshot.closed}; rejeitados: {snapshot.rejected}; "
                f"posicoes avaliadas: {snapshot.positions}."
            ),
            provider="MT5_DEMO",
            mt5_order_send_enabled=False,
            audit_log=self._demo_robot_audit_rows(),
        )
        object.__setattr__(self, "last_demo_robot_status", blocked)
        return blocked

    def run_demo_robot_once(
        self,
        pair: str,
        timeframe: str = "H1",
    ) -> DashboardDemoRobotViewModel:
        """Executa um ciclo real na conta MT5 demo, quando habilitado por env."""
        if not self._mt5_demo_execution_enabled():
            return self.arm_demo_robot(pair=pair, timeframe=timeframe)
        self.mt5_demo_robot_service.enabled = True
        return self.evaluate_armed_demo_robot_once(pair=pair, timeframe=timeframe)

    def run_demo_robot_for_all(
        self,
        pairs: list[str] | None = None,
        timeframe: str = "H1",
    ) -> DashboardDemoRobotViewModel:
        """Executa um ciclo demo para todos os pares MT5 informados."""
        forex = self.get_mt5_forex_signals()
        available_pairs = [
            str(getattr(row, "pair", "")).strip()
            for row in forex.pairs
            if str(getattr(row, "pair", "")).strip()
            and str(getattr(row, "status", "")).upper() == "OK"
        ]
        requested_pairs = [pair for pair in (pairs or available_pairs) if pair]
        if not requested_pairs:
            object.__setattr__(
                self,
                "last_demo_robot_status",
                DashboardDemoRobotViewModel(
                    status="NO_SIGNAL",
                    message="Nenhum ativo MT5 disponivel para ciclo demo.",
                    selected_pair="TODOS",
                    timeframe=timeframe,
                    model="MULTI_ASSET",
                    decision="WAIT",
                    result_status="NO_SIGNAL",
                    result_message="Nenhuma ordem foi enviada ao MT5.",
                    provider="MT5_DEMO",
                    mt5_order_send_enabled=True,
                    audit_log=self._demo_robot_audit_rows(),
                ),
            )
            return self.last_demo_robot_status

        if not self._mt5_demo_execution_enabled():
            object.__setattr__(
                self,
                "last_demo_robot_status",
                DashboardDemoRobotViewModel(
                    status="DISABLED",
                    message=(
                        "Execucao MT5 Demo para todos os ativos bloqueada. "
                        "Defina TRADERIA_DEMO_EXECUTION_ENABLED=1."
                    ),
                    selected_pair="TODOS",
                    timeframe=timeframe,
                    model="MULTI_ASSET",
                    decision="MULTI_ASSET",
                    result_status="DISABLED",
                    result_message="Nenhuma ordem foi enviada ao MT5.",
                    provider="MT5_DEMO_DISABLED",
                    mt5_order_send_enabled=False,
                    audit_log=self._demo_robot_audit_rows(),
                ),
            )
            return self.last_demo_robot_status

        if self._mt5_model23_routing_enabled() or self._mt5_model29_routing_enabled() or self._mt5_model24_routing_enabled():
            # O roteamento M23 ja percorre todos os pares e fontes selecionadas
            # dentro de evaluate_armed_demo_robot_once("TODOS"). No modo
            # combinado, a mesma passagem tambem produz as ordens diretas.
            return self.evaluate_armed_demo_robot_once(
                pair="TODOS",
                timeframe=timeframe,
            )

        audit_start = len(self.demo_robot_execution_service.list_audit_log())
        results = [
            self.run_demo_robot_once(pair=pair, timeframe=timeframe)
            for pair in requested_pairs
        ]
        cycle_audit = self.demo_robot_execution_service.list_audit_log()[audit_start:]
        accepted = sum(1 for row in cycle_audit if bool(getattr(row, "accepted", False)))
        rejected = sum(
            1
            for row in cycle_audit
            if not bool(getattr(row, "accepted", False))
            and str(getattr(row, "status", "") or "").upper() == "REJECTED"
        )
        if not cycle_audit:
            accepted = sum(1 for result in results if result.result_status == "ACCEPTED")
            rejected = sum(1 for result in results if result.status == "REJECTED")
        no_order = sum(
            1
            for result in results
            if result.status in {
                "NO_ORDER",
                "NO_SIGNAL",
                "AGUARDANDO_PLANO",
                "ARMED_WAITING",
            }
        )
        disabled = sum(1 for result in results if result.status == "DISABLED")
        message = (
            "Ciclo MT5 Demo para todos os ativos concluido: "
            f"{accepted} aceita(s), {rejected} rejeitada(s), "
            f"{no_order} sem ordem, {disabled} desabilitada(s)."
        )
        object.__setattr__(
            self,
            "last_demo_robot_status",
            DashboardDemoRobotViewModel(
                status="BATCH_COMPLETED",
                message=message,
                selected_pair="TODOS",
                timeframe=timeframe,
                model="MULTI_ASSET",
                decision="MULTI_ASSET",
                result_status="BATCH_COMPLETED",
                result_message=message,
                provider="MT5_DEMO",
                real_order_enabled=False,
                mt5_order_send_enabled=True,
                audit_log=self._demo_robot_audit_rows(),
            ),
        )
        return self.last_demo_robot_status

    def _record_m23_context_diagnostic(self, symbol, source, parameters):
        """Record context availability separately from trading-rule decisions."""
        try:
            import json as context_json
            from pathlib import Path as ContextPath
            from datetime import datetime as ContextDateTime, timezone as ContextTimezone
            payload = {
                "updated_at": ContextDateTime.now(ContextTimezone.utc).isoformat(),
                "symbol": symbol,
                "source_model": source,
                **{key: value for key, value in parameters.items()
                   if key.startswith(("m23_context_", "m23_pattern_filter_", "m23_additional_"))},
            }
            path = ContextPath(".traderia/runtime/m23_context_sync_latest.json")
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(context_json.dumps(payload, ensure_ascii=True), encoding="utf-8")
        except (OSError, TypeError, ValueError):
            pass

    def _record_m7_execution_diagnostic(self, phase, model, row, plan, result=None):
        """Record latest M7 execution gate without altering its decision."""
        if str(getattr(row, "pair", "")).upper() != "XAUUSD" or "MODELO_7_" not in str(model):
            return
        try:
            import json as diagnostic_json
            from pathlib import Path as DiagnosticPath
            from datetime import datetime as DiagnosticDateTime, timezone as DiagnosticTimezone
            payload = dict(updated_at=DiagnosticDateTime.now(DiagnosticTimezone.utc).isoformat(),
                phase=phase, model=model, pair=row.pair, decision=row.decision,
                theoretical_status=getattr(row, "theoretical_entry_status", ""),
                candle=getattr(row, "theoretical_entry_candle", ""),
                plan_status=plan.status, plan_reason=plan.reason,
                result_status=getattr(result, "status", ""), result_message=getattr(result, "message", ""))
            path = DiagnosticPath(".traderia/runtime/m7_execution_" + phase + ".json")
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(diagnostic_json.dumps(payload, ensure_ascii=True), encoding="utf-8")
        except Exception:
            pass

    def _ordered_demo_model_candidates_per_pair(
        self,
        candidates: list[
            tuple[str, DashboardMT5ForexSignalRowViewModel, MT5ResearchTradePlan]
        ],
    ) -> list[tuple[str, DashboardMT5ForexSignalRowViewModel, MT5ResearchTradePlan]]:
        """Ordena modelos sem criar dependencia operacional entre eles."""
        priority = {
            MT5_OPERATIONAL_MODEL_1: 10,
            MT5_OPERATIONAL_MODEL_2: 20,
            MT5_OPERATIONAL_MODEL_3: 30,
            MT5_OPERATIONAL_MODEL_4: 40,
            MT5_OPERATIONAL_MODEL_5: 50,
            MT5_OPERATIONAL_MODEL_6: 60,
            MT5_OPERATIONAL_MODEL_7: 70,
            MT5_OPERATIONAL_MODEL_8: 80,
            MT5_OPERATIONAL_MODEL_9: 90,
            MT5_OPERATIONAL_MODEL_10: 100,
            MT5_OPERATIONAL_MODEL_11: 110,
            MT5_OPERATIONAL_MODEL_12: 120,
            MT5_OPERATIONAL_MODEL_13: 130,
            MT5_OPERATIONAL_MODEL_14: 140,
            MT5_OPERATIONAL_MODEL_15: 150,
            MT5_OPERATIONAL_MODEL_16: 160,
            MT5_OPERATIONAL_MODEL_17: 170,
            MT5_OPERATIONAL_MODEL_18: 180,
            MT5_OPERATIONAL_MODEL_19: 190,
            MT5_OPERATIONAL_MODEL_20: 200,
            MT5_OPERATIONAL_MODEL_21: 210,
            MT5_OPERATIONAL_MODEL_22: 220,
        }
        return sorted(candidates, key=lambda item: priority.get(item[0], 999))

    def _candidate_rows_for_demo_robot(
        self,
        forex: MT5ForexSignalDashboard,
        pair: str,
    ) -> list[object]:
        from core.weekly_robot_schedule import weekly_entry_allowed
        requested = str(pair or "TODOS").upper()
        rows = [
            row
            for row in list(getattr(forex, "pairs", []) or [])
            if str(getattr(row, "status", "")).upper() == "OK"
            and weekly_entry_allowed(str(getattr(row, "pair", "")))
        ]
        if requested in {"TODOS", "ALL"}:
            return rows
        return [
            row
            for row in rows
            if str(getattr(row, "pair", "")).upper() == requested
        ]

    def _mt5_model30_variant_from_source(self, row, plan, *, source_operational_model):
        from application.model30_independent import reference_state, variant
        from types import SimpleNamespace
        try:
            if plan.status != "PLANO_VALIDO" or plan.direction not in {"BUY", "SELL"}:
                return None
            from domain.operational_model_policy import operational_model_number
            state = reference_state(self.demo_robot_execution_service.provider, str(row.pair),
                                    source_number=operational_model_number(source_operational_model))
            volume = self.mt5_demo_robot_service._execution_volume(
                SimpleNamespace(operational_model=source_operational_model), plan)
            candidate = variant(row, plan, source_operational_model, state, volume)
            model, out_row, out_plan = candidate
            self.lab_operational_decision_cache[(model, str(row.pair))] = {
                "Fonte": source_operational_model, "Par": str(row.pair),
                "Direcao": out_plan.direction, "Status": out_plan.status,
                "Entrada": out_plan.entry_price, "Stop": out_plan.stop, "Alvo": out_plan.target,
                "Modo M7": state["mode"], "Motivo": state.get("reason") or "M30 normal; filtro de canal da fonte no M23",
                "Atualizado": datetime.now(timezone.utc).isoformat(),
            }
            return candidate
        except Exception as exc:
            object.__setattr__(self, "model30_independent_error", str(exc)[:300])
            return None

    @observe_plans("M23", executor="M23")
    def _mt5_model23_variant_from_source(
        self,
        row: DashboardMT5ForexSignalRowViewModel,
        plan: MT5ResearchTradePlan,
        *,
        source_operational_model: str,
    ) -> tuple[DashboardMT5ForexSignalRowViewModel, MT5ResearchTradePlan]:
        """Preserva todo o contrato da fonte e adiciona a gestao da cesta."""
        source_number = operational_model_number(source_operational_model)
        source_label = f"M{source_number}" if source_number is not None else "N/D"
        normalized_source = str(source_operational_model or "").upper()
        parameters = dict(plan.stop_management_parameters or {})
        source_entry_setup = str(row.active_model or "").strip()
        source_entry_type = model23_entry_type(
            parameters,
            entry_setup=source_entry_setup,
            alpha_id=plan.alpha_id,
        )
        if not source_entry_type:
            source_entry_type = str(plan.alpha_id or source_label).upper()
        entry_order_type = str(
            parameters.get("active_entry_order_type") or ""
        ).upper()
        structural_target = self._positive_float(
            parameters.get("structural_target_price"),
            0.0,
        )
        entry_price = self._positive_float(plan.entry_price, 0.0)
        stop_price = self._positive_float(plan.stop, 0.0)
        is_xau_reentry = (
            normalized_source in {
                MT5_OPERATIONAL_MODEL_8,
                *XAU_TREND_FILTER_MODEL_IDS,
            }
            and entry_order_type in {"BUY_STOP", "SELL_STOP"}
        )
        structural_target_valid = bool(
            is_xau_reentry
            and structural_target > 0.0
            and entry_price > 0.0
            and (
                structural_target > entry_price
                if str(plan.direction or "").upper() == "BUY"
                else structural_target < entry_price
            )
        )
        basket_target = structural_target if structural_target_valid else plan.target
        basket_risk = abs(entry_price - stop_price)
        basket_reward = float(plan.reward_pips or 0.0)
        basket_risk_reward = float(plan.risk_reward or 0.0)
        if structural_target_valid:
            basket_reward = abs(float(basket_target) - entry_price)
            basket_risk_reward = (
                basket_reward / basket_risk
                if basket_risk > 0.0 and basket_reward > 0.0
                else 0.0
            )
        parameters.update(
            {
                "source_operational_model": normalized_source,
                "source_model_label": source_label,
                "source_entry_setup": source_entry_setup,
                "source_alpha_id": plan.alpha_id,
                "m23_entry_type": source_entry_type,
                "source_initial_stop": plan.stop,
                "source_target": plan.target,
                "source_exit_model": plan.exit_model,
                "source_stop_management": plan.stop_management,
                "source_stop_management_reason": plan.stop_management_reason,
                "source_beta_id": plan.beta_id,
                "source_beta_version": plan.beta_version,
                "source_beta_mode": plan.beta_mode,
                "full_exit_usd": account_basket_target(MODEL_23_FULL_EXIT_USD),
                "m23_structural_target_enabled": structural_target_valid,
                "m23_structural_target_price": (
                    structural_target if structural_target_valid else None
                ),
            }
        )
        market_service = getattr(self, "mt5_market_data_service", None)
        context_rows = list(getattr(market_service, "latest_forex_candles", {}).get(
            (str(row.pair).upper(), "M5"), ()) or ())
        from time import perf_counter as context_clock
        context_key = (str(row.pair).upper(), "M5")
        observed_at = getattr(market_service, "m23_context_observed_at", {}).get(context_key)
        observation_age = context_clock() - observed_at if observed_at is not None else None
        seed_only = context_key in getattr(market_service, "supplemental_forex_seed_only_keys", set())
        feed_current = observation_age is not None and 0 <= observation_age <= 60 and not seed_only
        context_window = _MODEL23_SOURCE_CONTEXT.build(
            context_rows if feed_current else (),
            expected_candle=parameters.get("indicator_closed_candle_time"),
        )
        if not feed_current:
            context_window = replace(
                context_window, status="LIVE_DATA_UNCONFIRMED",
                reason="Candles M5 precisam de leitura MT5 confirmada nos ultimos 60 segundos.",
            )
        parameters["m23_context_observation_age_seconds"] = observation_age
        parameters["m23_context_seed_only"] = seed_only
        pattern_filter = _MODEL23_PATTERN_FILTER_SERVICE.evaluate(
            source_model=normalized_source,
            symbol=str(row.pair),
            entry_type=source_entry_type,
            direction=str(plan.direction or row.decision or "WAIT"),
            record=context_window.record,
            history=context_window.history,
            expected_record_time=context_window.expected_time,
            decision_time=context_window.decision_time,
        )
        parameters.update(context_window.audit())
        parameters.update({
            "m23_pattern_filter_context_id": pattern_filter.context_pattern_id,
            "m23_pattern_filter_context_timestamp": pattern_filter.context_timestamp,
            "m23_pattern_filter_context_snapshot": pattern_filter.context_snapshot,
            "m23_pattern_filter_context_status": pattern_filter.context_status,
            "m23_pattern_filter_report_generated_at": pattern_filter.report_generated_at,
        })
        context_not_ready = (
            context_window.status != "ALIGNED" or pattern_filter.context_status != "VALID"
        )
        pattern_filter_blocks = pattern_filter.decision == "BLOCK" or context_not_ready
        parameters["m23_context_waiting_for_data"] = context_not_ready
        parameters.update(
            {
                "m23_pattern_filter_mode": MODEL_23_PATTERN_FILTER_MODE,
                "m23_pattern_filter_decision": pattern_filter.decision,
                "m23_pattern_filter_rule_id": pattern_filter.rule_id,
                "m23_pattern_filter_pattern_id": pattern_filter.pattern_id,
                "m23_pattern_filter_reason": pattern_filter.reason,
                "m23_pattern_filter_samples": pattern_filter.samples,
                "m23_pattern_filter_validation_expectancy": (
                    pattern_filter.validation_expectancy
                ),
                "m23_pattern_filter_oos_expectancy": (
                    pattern_filter.oos_expectancy
                ),
                "m23_pattern_filter_blocks_execution": pattern_filter_blocks,
                "m23_pattern_filter_original_direction": str(
                    plan.direction or row.decision or "WAIT"
                ).upper(),
            }
        )
        additional_filter = evaluate_additional_filters(
            catalog=load_catalog(),
            source_model=normalized_source,
            symbol=str(row.pair),
            direction=str(plan.direction or row.decision or "WAIT"),
            context_snapshot=pattern_filter.context_snapshot,
            context_status=pattern_filter.context_status if not context_not_ready else "INVALID",
        )
        parameters.update({
            "m23_additional_mode": additional_filter.mode,
            "m23_additional_status": additional_filter.status,
            "m23_additional_matched_ids": list(additional_filter.matched_ids),
            "m23_additional_matched_labels": list(additional_filter.matched_labels),
            "m23_additional_blocks_execution": additional_filter.blocks_execution,
            "m23_additional_reason": additional_filter.reason,
        })
        # Persist the exact inputs even when a signal is waiting or blocked.
        self._record_m23_context_diagnostic(str(row.pair), normalized_source, parameters)
        if pattern_filter_blocks:
            status = 'M23_CONTEXT_WAITING' if context_not_ready else 'M23_PATTERN_FILTER_BLOCKED'
            reason = (
                'M23 aguarda contexto M5 sincronizado: ' + (
                    context_window.reason if context_window.status != 'ALIGNED' else pattern_filter.reason
                ) if context_not_ready else pattern_filter.reason
            )
            return (
                replace(
                    row,
                    decision="WAIT",
                    theoretical_entry_direction="WAIT",
                    theoretical_entry_status=status,
                    theoretical_entry_price=None,
                    theoretical_entry_reason=reason,
                    research_plan_status=status,
                    research_plan_entry_price=None,
                    research_plan_stop=None,
                    research_plan_target=None,
                    research_plan_reason=reason,
                ),
                replace(
                    plan,
                    direction="WAIT",
                    entry_price=None,
                    stop=None,
                    target=None,
                    status=status,
                    reason=reason,
                    invalid_reason=status,
                    invalid_fields=("m23_pattern_filter",),
                    stop_management_parameters=parameters,
                ),
            )
        if additional_filter.blocks_execution:
            status = "M23_ADDITIONAL_FILTER_BLOCKED"
            reason = additional_filter.reason
            return (
                replace(
                    row, decision="WAIT", theoretical_entry_direction="WAIT",
                    theoretical_entry_status=status, theoretical_entry_price=None,
                    theoretical_entry_reason=reason, research_plan_status=status,
                    research_plan_entry_price=None, research_plan_stop=None,
                    research_plan_target=None, research_plan_reason=reason,
                ),
                replace(
                    plan, direction="WAIT", entry_price=None, stop=None, target=None,
                    status=status, reason=reason, invalid_reason=status,
                    invalid_fields=("m23_additional_filter",),
                    stop_management_parameters=parameters,
                ),
            )
        if is_xau_reentry and not structural_target_valid:
            status = "M23_XAU_AGUARDA_ALVO_ESTRUTURAL_CONFIRMADO"
            reason = (
                "M23 aguardando ultimo topo/fundo M5 confirmado no lado "
                "favoravel antes de armar a reentrada XAU."
            )
            return (
                replace(
                    row,
                    decision="WAIT",
                    theoretical_entry_direction="WAIT",
                    theoretical_entry_status=status,
                    theoretical_entry_price=None,
                    theoretical_entry_reason=reason,
                    research_plan_status=status,
                    research_plan_entry_price=None,
                    research_plan_stop=None,
                    research_plan_target=None,
                    research_plan_reason=reason,
                ),
                replace(
                    plan,
                    direction="WAIT",
                    entry_price=None,
                    stop=None,
                    target=None,
                    status=status,
                    reason=reason,
                    invalid_reason=status,
                    invalid_fields=("structural_target",),
                    stop_management_parameters=parameters,
                ),
            )
        basket_plan = replace(
            plan,
            target=basket_target,
            risk_reward=basket_risk_reward,
            reward_pips=basket_reward,
            reward_percent=(
                abs(basket_reward / entry_price)
                if structural_target_valid and entry_price > 0.0
                else float(plan.reward_percent or 0.0)
            ),
            exit_model=MODEL_23_BETA_VERSION,
            stop_reason=f"M23 copiou o SL individual do {source_label}: {plan.stop_reason}",
            target_reason=(
                "M23 XAU usa o ultimo topo/fundo M5 estrutural confirmado; "
                "a cesta tambem encerra em +US$1.000, o que ocorrer primeiro."
                if structural_target_valid
                else f"M23 copiou o TP individual do {source_label}: {plan.target_reason}"
            ),
            stop_management=MODEL_23_EXIT_POLICY,
            stop_management_parameters=parameters,
            stop_management_reason=(
                "Entrada, SL, TP e saida dinamica permanecem sob o contrato da "
                "fonte; adicionalmente, a cesta faz Full Exit a mercado em "
                "+US$1.000."
            ),
            alpha_id=MODEL_23_ALPHA_ID,
            alpha_version=MODEL_23_ALPHA_VERSION,
            beta_id=MODEL_23_BETA_ID,
            beta_version=MODEL_23_BETA_VERSION,
            beta_mode="FULL_EXIT_1000_ONLY",
            beta_reason="Zeragem coletiva somente em +US$1.000 liquidos.",
            source=MODEL_23_ENTRY_SOURCE,
            reason=(
                f"M23 herdou o contrato operacional completo do {source_label}: "
                f"{plan.reason}"
            ),
        )
        basket_row = replace(
            row,
            active_model=f"M23 <- {source_label} | {row.active_model}",
            reason=f"M23 captou a entrada valida do {source_label}. {row.reason}",
            lab_alpha_id=MODEL_23_ALPHA_ID,
            lab_alpha_version=MODEL_23_ALPHA_VERSION,
            beta_id=MODEL_23_BETA_ID,
            beta_version=MODEL_23_BETA_VERSION,
            beta_mode="FULL_EXIT_1000_ONLY",
            lab_parameters=parameters,
            lab_configuration_source=MODEL_23_ENTRY_SOURCE,
            research_plan_source=MODEL_23_ENTRY_SOURCE,
            research_plan_reason=(
                f"Entrada e saidas nativas originadas no {source_label}; "
                "Full Exit coletivo adicional em +US$1.000."
            ),
            research_plan_target=basket_target,
            research_plan_risk_reward=basket_risk_reward,
        )
        return basket_row, basket_plan

    def _apply_model29_m7_mode(self, row, plan, source_label):
        from application.source_channel_gate import reference_state, parameters as gate_parameters
        parameters = dict(plan.stop_management_parameters or {})
        try:
            state = reference_state(self.demo_robot_execution_service.provider, str(row.pair), int(source_label[1:]), route="M29")
            parameters.update(gate_parameters(state, int(source_label[1:]), plan.direction))
            mode = state.get("mode", "NORMAL")
            parameters.update(m29_mirrored=mode == "ESPELHADO", m29_sequence_mode=mode)
            parameters[f"m29_{source_label.lower()}_mode"] = mode
            if state["blocked"]:
                raise ValueError(state.get("reason") or f"{source_label}: canal de baixa no M23 suspende reforco")
            if mode == "ESPELHADO":
                from application.gold_mirror_reinforcement import mirror_plan
                plan = mirror_plan(plan, parameters)
                parameters = plan.stop_management_parameters
                row = replace(row, decision=plan.direction, theoretical_entry_direction=plan.direction)
            return replace(row, lab_parameters=parameters), replace(plan, stop_management_parameters=parameters)
        except (OSError, RuntimeError, ValueError, TypeError, AttributeError) as exc:
            return (replace(row, decision="WAIT", theoretical_entry_direction="WAIT",
                            theoretical_entry_reason=str(exc), research_plan_status="SOURCE_CHANNEL_WAITING"),
                    replace(plan, direction="WAIT", status="SOURCE_CHANNEL_WAITING",
                            invalid_reason=str(exc), stop_management_parameters=parameters))

    @observe_plans("M29", executor="M29")
    def _mt5_model29_variant_from_source(
        self,
        row: DashboardMT5ForexSignalRowViewModel,
        plan: MT5ResearchTradePlan,
        *,
        source_operational_model: str,
    ) -> tuple[DashboardMT5ForexSignalRowViewModel, MT5ResearchTradePlan]:
        """Preserva todo o contrato da fonte e adiciona a gestao da cesta."""
        additional_catalog = load_catalog(Path(__file__).resolve().parents[1] / "config/m29_additional_filters.json")
        try:
            configuration_ready = _MODEL29_PATTERN_FILTER_SERVICE.load() is not None and additional_catalog.status == "READY"
        except (OSError, ValueError, TypeError):
            configuration_ready = False
        if source_operational_model not in MT5_MODEL_29_SOURCE_MODEL_IDS or not configuration_ready:
            reason = "M29 aguarda fonte autorizada e configuracoes proprias validas."
            return (
                replace(row, decision="WAIT", theoretical_entry_direction="WAIT",
                        research_plan_status="M29_CONFIG_WAITING", research_plan_reason=reason),
                replace(plan, direction="WAIT", status="M29_CONFIG_WAITING", reason=reason,
                        entry_price=None, stop=None, target=None, invalid_reason=reason),
            )
        source_number = operational_model_number(source_operational_model)
        source_label = f"M{source_number}" if source_number is not None else "N/D"
        normalized_source = str(source_operational_model or "").upper()
        parameters = dict(plan.stop_management_parameters or {})
        source_entry_setup = str(row.active_model or "").strip()
        source_entry_type = model29_entry_type(
            parameters,
            entry_setup=source_entry_setup,
            alpha_id=plan.alpha_id,
        )
        if not source_entry_type:
            source_entry_type = str(plan.alpha_id or source_label).upper()
        entry_order_type = str(
            parameters.get("active_entry_order_type") or ""
        ).upper()
        structural_target = self._positive_float(
            parameters.get("structural_target_price"),
            0.0,
        )
        entry_price = self._positive_float(plan.entry_price, 0.0)
        stop_price = self._positive_float(plan.stop, 0.0)
        is_xau_reentry = (
            normalized_source in {
                MT5_OPERATIONAL_MODEL_8,
                *XAU_TREND_FILTER_MODEL_IDS,
            }
            and entry_order_type in {"BUY_STOP", "SELL_STOP"}
        )
        structural_target_valid = bool(
            is_xau_reentry
            and structural_target > 0.0
            and entry_price > 0.0
            and (
                structural_target > entry_price
                if str(plan.direction or "").upper() == "BUY"
                else structural_target < entry_price
            )
        )
        basket_target = structural_target if structural_target_valid else plan.target
        basket_risk = abs(entry_price - stop_price)
        basket_reward = float(plan.reward_pips or 0.0)
        basket_risk_reward = float(plan.risk_reward or 0.0)
        if structural_target_valid:
            basket_reward = abs(float(basket_target) - entry_price)
            basket_risk_reward = (
                basket_reward / basket_risk
                if basket_risk > 0.0 and basket_reward > 0.0
                else 0.0
            )
        parameters.update(
            {
                "source_operational_model": normalized_source,
                "source_model_label": source_label,
                "source_entry_setup": source_entry_setup,
                "source_alpha_id": plan.alpha_id,
                "m29_entry_type": source_entry_type,
                "source_initial_stop": plan.stop,
                "source_target": plan.target,
                "source_exit_model": plan.exit_model,
                "source_stop_management": plan.stop_management,
                "source_stop_management_reason": plan.stop_management_reason,
                "source_beta_id": plan.beta_id,
                "source_beta_version": plan.beta_version,
                "source_beta_mode": plan.beta_mode,
                "full_exit_usd": account_basket_target(MODEL_29_FULL_EXIT_USD),
                "m29_structural_target_enabled": structural_target_valid,
                "m29_structural_target_price": (
                    structural_target if structural_target_valid else None
                ),
            }
        )
        market_service = getattr(self, "mt5_market_data_service", None)
        context_rows = list(getattr(market_service, "latest_forex_candles", {}).get(
            (str(row.pair).upper(), "M5"), ()) or ())
        from time import perf_counter as context_clock
        context_key = (str(row.pair).upper(), "M5")
        observed_at = getattr(market_service, "m23_context_observed_at", {}).get(context_key)
        observation_age = context_clock() - observed_at if observed_at is not None else None
        seed_only = context_key in getattr(market_service, "supplemental_forex_seed_only_keys", set())
        feed_current = observation_age is not None and 0 <= observation_age <= 60 and not seed_only
        context_window = _MODEL29_SOURCE_CONTEXT.build(
            context_rows if feed_current else (),
            expected_candle=parameters.get("indicator_closed_candle_time"),
        )
        if not feed_current:
            context_window = replace(
                context_window, status="LIVE_DATA_UNCONFIRMED",
                reason="Candles M5 precisam de leitura MT5 confirmada nos ultimos 60 segundos.",
            )
        parameters["m29_context_observation_age_seconds"] = observation_age
        parameters["m29_context_seed_only"] = seed_only
        pattern_filter = _MODEL29_PATTERN_FILTER_SERVICE.evaluate(
            source_model=normalized_source,
            symbol=str(row.pair),
            entry_type=source_entry_type,
            direction=str(plan.direction or row.decision or "WAIT"),
            record=context_window.record,
            history=context_window.history,
            expected_record_time=context_window.expected_time,
            decision_time=context_window.decision_time,
        )
        parameters.update({key.replace("m23_", "m29_", 1): value for key, value in context_window.audit().items()})
        parameters.update({
            "m29_pattern_filter_context_id": pattern_filter.context_pattern_id,
            "m29_pattern_filter_context_timestamp": pattern_filter.context_timestamp,
            "m29_pattern_filter_context_snapshot": pattern_filter.context_snapshot,
            "m29_pattern_filter_context_status": pattern_filter.context_status,
            "m29_pattern_filter_report_generated_at": pattern_filter.report_generated_at,
        })
        context_not_ready = (
            context_window.status != "ALIGNED" or pattern_filter.context_status != "VALID"
        )
        pattern_filter_blocks = pattern_filter.decision == "BLOCK" or context_not_ready
        parameters["m29_context_waiting_for_data"] = context_not_ready
        parameters.update(
            {
                "m29_pattern_filter_mode": MODEL_29_PATTERN_FILTER_MODE,
                "m29_pattern_filter_decision": pattern_filter.decision,
                "m29_pattern_filter_rule_id": pattern_filter.rule_id,
                "m29_pattern_filter_pattern_id": pattern_filter.pattern_id,
                "m29_pattern_filter_reason": pattern_filter.reason,
                "m29_pattern_filter_samples": pattern_filter.samples,
                "m29_pattern_filter_validation_expectancy": (
                    pattern_filter.validation_expectancy
                ),
                "m29_pattern_filter_oos_expectancy": (
                    pattern_filter.oos_expectancy
                ),
                "m29_pattern_filter_blocks_execution": pattern_filter_blocks,
                "m29_pattern_filter_original_direction": str(
                    plan.direction or row.decision or "WAIT"
                ).upper(),
            }
        )
        additional_filter = evaluate_additional_filters(
            catalog=additional_catalog,
            source_model=normalized_source,
            symbol=str(row.pair),
            direction=str(plan.direction or row.decision or "WAIT"),
            context_snapshot=pattern_filter.context_snapshot,
            context_status=pattern_filter.context_status if not context_not_ready else "INVALID",
        )
        parameters.update({
            "m29_additional_mode": additional_filter.mode,
            "m29_additional_status": additional_filter.status,
            "m29_additional_matched_ids": list(additional_filter.matched_ids),
            "m29_additional_matched_labels": list(additional_filter.matched_labels),
            "m29_additional_blocks_execution": additional_filter.blocks_execution,
            "m29_additional_reason": additional_filter.reason,
        })
        # Persist the exact inputs even when a signal is waiting or blocked.
        self._record_m29_context_diagnostic(str(row.pair), normalized_source, parameters)
        if pattern_filter_blocks:
            status = 'M29_CONTEXT_WAITING' if context_not_ready else 'M29_PATTERN_FILTER_BLOCKED'
            reason = (
                'M29 aguarda contexto M5 sincronizado: ' + (
                    context_window.reason if context_window.status != 'ALIGNED' else pattern_filter.reason
                ) if context_not_ready else pattern_filter.reason
            )
            return (
                replace(
                    row,
                    decision="WAIT",
                    theoretical_entry_direction="WAIT",
                    theoretical_entry_status=status,
                    theoretical_entry_price=None,
                    theoretical_entry_reason=reason,
                    research_plan_status=status,
                    research_plan_entry_price=None,
                    research_plan_stop=None,
                    research_plan_target=None,
                    research_plan_reason=reason,
                ),
                replace(
                    plan,
                    direction="WAIT",
                    entry_price=None,
                    stop=None,
                    target=None,
                    status=status,
                    reason=reason,
                    invalid_reason=status,
                    invalid_fields=("m29_pattern_filter",),
                    stop_management_parameters=parameters,
                ),
            )
        if additional_filter.blocks_execution:
            status = "M29_ADDITIONAL_FILTER_BLOCKED"
            reason = additional_filter.reason
            return (
                replace(
                    row, decision="WAIT", theoretical_entry_direction="WAIT",
                    theoretical_entry_status=status, theoretical_entry_price=None,
                    theoretical_entry_reason=reason, research_plan_status=status,
                    research_plan_entry_price=None, research_plan_stop=None,
                    research_plan_target=None, research_plan_reason=reason,
                ),
                replace(
                    plan, direction="WAIT", entry_price=None, stop=None, target=None,
                    status=status, reason=reason, invalid_reason=status,
                    invalid_fields=("m29_additional_filter",),
                    stop_management_parameters=parameters,
                ),
            )
        if is_xau_reentry and not structural_target_valid:
            status = "M29_XAU_AGUARDA_ALVO_ESTRUTURAL_CONFIRMADO"
            reason = (
                "M29 aguardando ultimo topo/fundo M5 confirmado no lado "
                "favoravel antes de armar a reentrada XAU."
            )
            return (
                replace(
                    row,
                    decision="WAIT",
                    theoretical_entry_direction="WAIT",
                    theoretical_entry_status=status,
                    theoretical_entry_price=None,
                    theoretical_entry_reason=reason,
                    research_plan_status=status,
                    research_plan_entry_price=None,
                    research_plan_stop=None,
                    research_plan_target=None,
                    research_plan_reason=reason,
                ),
                replace(
                    plan,
                    direction="WAIT",
                    entry_price=None,
                    stop=None,
                    target=None,
                    status=status,
                    reason=reason,
                    invalid_reason=status,
                    invalid_fields=("structural_target",),
                    stop_management_parameters=parameters,
                ),
            )
        basket_plan = replace(
            plan,
            target=basket_target,
            risk_reward=basket_risk_reward,
            reward_pips=basket_reward,
            reward_percent=(
                abs(basket_reward / entry_price)
                if structural_target_valid and entry_price > 0.0
                else float(plan.reward_percent or 0.0)
            ),
            exit_model=MODEL_29_BETA_VERSION,
            stop_reason=f"M29 copiou o SL individual do {source_label}: {plan.stop_reason}",
            target_reason=(
                "M29 XAU usa o ultimo topo/fundo M5 estrutural confirmado; "
                "a cesta tambem encerra em +US$1.000, o que ocorrer primeiro."
                if structural_target_valid
                else f"M29 copiou o TP individual do {source_label}: {plan.target_reason}"
            ),
            stop_management=MODEL_29_EXIT_POLICY,
            stop_management_parameters=parameters,
            stop_management_reason=(
                "Entrada, SL, TP e saida dinamica permanecem sob o contrato da "
                "fonte; adicionalmente, a cesta faz Full Exit a mercado em "
                "+US$1.000."
            ),
            alpha_id=MODEL_29_ALPHA_ID,
            alpha_version=MODEL_29_ALPHA_VERSION,
            beta_id=MODEL_29_BETA_ID,
            beta_version=MODEL_29_BETA_VERSION,
            beta_mode="FULL_EXIT_1000_ONLY",
            beta_reason="Zeragem coletiva somente em +US$1.000 liquidos.",
            source=MODEL_29_ENTRY_SOURCE,
            reason=(
                f"M29 herdou o contrato operacional completo do {source_label}: "
                f"{plan.reason}"
            ),
        )
        basket_row = replace(
            row,
            active_model=f"M29 <- {source_label} | {row.active_model}",
            reason=f"M29 captou a entrada valida do {source_label}. {row.reason}",
            lab_alpha_id=MODEL_29_ALPHA_ID,
            lab_alpha_version=MODEL_29_ALPHA_VERSION,
            beta_id=MODEL_29_BETA_ID,
            beta_version=MODEL_29_BETA_VERSION,
            beta_mode="FULL_EXIT_1000_ONLY",
            lab_parameters=parameters,
            lab_configuration_source=MODEL_29_ENTRY_SOURCE,
            research_plan_source=MODEL_29_ENTRY_SOURCE,
            research_plan_reason=(
                f"Entrada e saidas nativas originadas no {source_label}; "
                "Full Exit coletivo adicional em +US$1.000."
            ),
            research_plan_target=basket_target,
            research_plan_risk_reward=basket_risk_reward,
        )
        return self._apply_model29_m7_mode(basket_row, basket_plan, source_label)

    def _evaluate_model29_risk_gate(
        self,
        pair: str,
        timeframe: str,
    ) -> DashboardDemoRobotViewModel | None:
        """Prioriza a defesa financeira M29 antes de candles e novas entradas."""
        if not self._mt5_model29_routing_enabled():
            return None
        try:
            snapshot = Model29BasketManager(
                execution_service=self.demo_robot_execution_service,
            ).evaluate_once()
        except (OSError, RuntimeError, TypeError, ValueError) as exc:
            blocked = DashboardDemoRobotViewModel(
                status="M29_RISK_READ_BLOCKED",
                message=(
                    "M29 bloqueado: nao foi possivel confirmar o resultado "
                    "financeiro atual da cesta no MT5."
                ),
                selected_pair=pair,
                timeframe=timeframe,
                model=MT5_OPERATIONAL_MODEL_29,
                decision="WAIT",
                result_status="M29_RISK_READ_ERROR",
                result_message=str(exc),
                provider="MT5_DEMO",
                mt5_order_send_enabled=False,
                audit_log=self._demo_robot_audit_rows(),
            )
            object.__setattr__(self, "last_demo_robot_status", blocked)
            return blocked
        if snapshot.status not in {"CLOSING", "EXIT_SUBMITTED", "EXIT_PARTIAL"}:
            return None
        blocked = DashboardDemoRobotViewModel(
            status=snapshot.status,
            message="M29 zerando a cesta; novas entradas permanecem bloqueadas.",
            selected_pair=pair,
            timeframe=timeframe,
            model=MT5_OPERATIONAL_MODEL_29,
            decision="WAIT",
            result_status=snapshot.exit_reason or snapshot.status,
            result_message=(
                f"Fechados neste ciclo: {snapshot.closed}; "
                f"rejeitados: {snapshot.rejected}; "
                f"a confirmar no MT5: {snapshot.positions}."
            ),
            provider="MT5_DEMO",
            mt5_order_send_enabled=False,
            audit_log=self._demo_robot_audit_rows(),
        )
        object.__setattr__(self, "last_demo_robot_status", blocked)
        return blocked

    def _record_m29_context_diagnostic(self, symbol, source, parameters):
        """Record context availability separately from trading-rule decisions."""
        try:
            import json as context_json
            from pathlib import Path as ContextPath
            from datetime import datetime as ContextDateTime, timezone as ContextTimezone
            payload = {
                "updated_at": ContextDateTime.now(ContextTimezone.utc).isoformat(),
                "symbol": symbol,
                "source_model": source,
                **{key: value for key, value in parameters.items()
                   if key.startswith(("m29_context_", "m29_pattern_filter_", "m29_additional_"))},
            }
            path = ContextPath(".traderia/runtime/m29_context_sync_latest.json")
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(context_json.dumps(payload, ensure_ascii=True), encoding="utf-8")
        except (OSError, TypeError, ValueError):
            pass

    def _mt5_model24_variant_from_source(
        self,
        row: DashboardMT5ForexSignalRowViewModel,
        plan: MT5ResearchTradePlan,
        *,
        source_operational_model: str,
        source_ready: bool,
    ) -> tuple[DashboardMT5ForexSignalRowViewModel, MT5ResearchTradePlan]:
        """Materializa o M24 autonomo com uma unica leitura XAUUSD/M5."""
        del source_ready
        source = MT5_OPERATIONAL_MODEL_24
        source_label = MODEL_24_RUNTIME_SOURCE
        # O M24 nao herda o mercado da linha que abriu o ciclo. A linha e apenas
        # um envelope de transporte; o contrato operacional e sempre XAUUSD/M5.
        row = replace(row, pair=MODEL_8_SYMBOL, timeframe=MODEL_8_TIMEFRAME)
        plan = replace(plan, symbol=MODEL_8_SYMBOL, timeframe=MODEL_8_TIMEFRAME)
        candles = getattr(self.mt5_market_data_service, "latest_forex_candles", {})
        rows = list(candles.get((MODEL_8_SYMBOL, MODEL_8_TIMEFRAME), []) or [])[
            -OPERATIONAL_INDICATOR_RAW_CANDLES:
        ]
        initial = evaluate_model24_rsi50_market_entry(rows, entry_role="INITIAL")
        reentry = evaluate_model24_pending_reentry(rows)
        continuation_watch = model24_continuation_watch(source)
        continuation_target_exit_confirmed = False
        continuation = evaluate_model24_continuation(
            rows,
            watch=continuation_watch,
            target_exit_confirmed=continuation_target_exit_confirmed,
        )
        crossing_side = (
            initial.direction
            if initial.ready
            else continuation.direction
            if continuation.ready
            else reentry.direction
            if reentry.direction in {"BUY", "SELL"}
            else "WAIT"
        )
        role = (
            model24_market_entry_role(source, crossing_side)
            if crossing_side in {"BUY", "SELL"}
            else "INITIAL"
        )
        if continuation.ready and role == "REENTRY":
            role = "CONTINUATION"
        entry_decision = (
            initial
            if role == "INITIAL"
            else continuation
            if role == "CONTINUATION"
            else reentry
        )
        filter_reason = (
            "M24_REENTRY_PRECO_SMA20_E_RSI50_SEM_NOVO_CRUZAMENTO"
            if role == "REENTRY"
            else "M24_CONTINUATION_STOP_UM_PIP_ALEM_TP_INITIAL"
            if role == "CONTINUATION"
            else "M24_CRUZAMENTOS_PRECO_RSI_E_DISTANCIA_ATR"
        )

        source_parameters = {
            **dict(plan.stop_management_parameters or {}),
            "m24_setup_contract_version": MODEL_24_SETUP_CONTRACT_VERSION,
            "m24_setup_contract_fingerprint": MODEL_24_SETUP_CONTRACT_FINGERPRINT,
            "m24_last_price": entry_decision.last_price,
            "m24_rsi14": entry_decision.rsi14,
            "m24_previous_rsi14": entry_decision.previous_rsi14,
            "m24_sma20": entry_decision.sma20,
            "m24_sma50": entry_decision.sma50,
            "m24_atr14": entry_decision.atr14,
            "m24_distance_atr": entry_decision.distance_atr,
            "m24_distance_atr_min": MODEL_24_DISTANCE_ATR_MIN,
            "m24_distance_atr_filter_enabled": (
                MODEL_24_SETUP.distance_atr_filter_enabled
            ),
            "m24_distance_uses_direction": False,
        }
        use_market = role == "INITIAL" and entry_decision.ready
        use_structural = role == "REENTRY" and entry_decision.ready
        use_continuation = role == "CONTINUATION" and entry_decision.ready
        if use_market:
            direction = entry_decision.direction
            entry = float(entry_decision.entry_price or 0.0)
            stop = float(entry_decision.initial_stop or 0.0)
            active_order_type = "MARKET"
            entry_role = "INITIAL"
            reason = entry_decision.reason
            candle_time = entry_decision.closed_candle_time
        elif use_structural:
            direction = entry_decision.direction
            entry = float(entry_decision.entry_price or 0.0)
            stop = float(entry_decision.initial_stop or 0.0)
            active_order_type = str(entry_decision.entry_order_type or "").upper()
            if active_order_type not in {"MARKET", "BUY_STOP", "SELL_STOP"}:
                active_order_type = "BUY_STOP" if direction == "BUY" else "SELL_STOP"
            entry_role = "REENTRY"
            reason = entry_decision.reason
            candle_time = entry_decision.closed_candle_time
        elif use_continuation:
            direction = entry_decision.direction
            entry = float(entry_decision.entry_price or 0.0)
            stop = float(entry_decision.initial_stop or 0.0)
            active_order_type = str(entry_decision.entry_order_type or "").upper()
            if active_order_type not in {"BUY_STOP", "SELL_STOP"}:
                active_order_type = "BUY_STOP" if direction == "BUY" else "SELL_STOP"
            entry_role = "CONTINUATION"
            reason = entry_decision.reason
            candle_time = entry_decision.closed_candle_time
        else:
            wait_status = entry_decision.status
            wait_reason = (
                f"M24/{source_label}: {entry_decision.reason} "
                f"Filtro proprio: {filter_reason}."
            )
            parameters = {
                **source_parameters,
                "source_operational_model": source,
                "m24_entry_role": role,
                "m24_filter_status": filter_reason,
                "full_exit_usd": MODEL_24_FULL_EXIT_USD,
            }
            return (
                replace(
                    row,
                    decision="WAIT",
                    theoretical_entry_direction="WAIT",
                    theoretical_entry_status=wait_status,
                    theoretical_entry_price=None,
                    theoretical_entry_reason=wait_reason,
                    active_model="M24",
                    reason=wait_reason,
                    lab_alpha_id=MODEL_24_ALPHA_ID,
                    lab_alpha_version=MODEL_24_ALPHA_VERSION,
                    beta_id=MODEL_24_BETA_ID,
                    beta_version=MODEL_24_BETA_VERSION,
                    lab_parameters=parameters,
                    research_plan_status=wait_status,
                    research_plan_reason=wait_reason,
                ),
                replace(
                    plan,
                    direction="WAIT",
                    entry_price=None,
                    stop=None,
                    target=None,
                    status=wait_status,
                    reason=wait_reason,
                    invalid_reason=wait_status,
                    invalid_fields=("m24_entry_trigger",),
                    stop_management_parameters=parameters,
                ),
            )

        risk = abs(entry - stop)
        is_reentry = entry_role in {"REENTRY", "STRUCTURAL_REENTRY"}
        is_continuation = entry_role == "CONTINUATION"
        structural_target = (
            float(entry_decision.structural_target_price or 0.0)
            if is_reentry or entry_role == "INITIAL"
            else 0.0
        )
        structural_target_valid = bool(
            (is_reentry or entry_role == "INITIAL")
            and structural_target > 0.0
            and (
                structural_target > entry
                if direction == "BUY"
                else structural_target < entry
            )
        )
        fixed_target_distance = (
            MODEL_24_SETUP.continuation_target_distance
            if is_continuation
            else 0.0
        )
        individual_target = (
            structural_target
            if structural_target_valid
            else round(
                entry
                + (
                    fixed_target_distance
                    if direction == "BUY"
                    else -fixed_target_distance
                ),
                2,
            )
            if fixed_target_distance > 0.0
            else 0.0
        )
        individual_target_valid = bool(
            individual_target > 0.0
            and (
                individual_target > entry
                if direction == "BUY"
                else individual_target < entry
            )
        )
        if is_reentry and not structural_target_valid:
            wait_status = "M24_REENTRY_AGUARDA_ALVO_ESTRUTURAL_VALIDO"
            wait_reason = (
                f"M24/{source_label}: microtopo/microfundo anterior ausente ou "
                "fora do lado lucrativo da reentrada; TP e obrigatorio."
            )
            wait_parameters = {
                **source_parameters,
                "source_operational_model": source,
                "m24_entry_role": entry_role,
                "m24_reentry_position": True,
                "m24_individual_target_enabled": False,
                "full_exit_usd": MODEL_24_FULL_EXIT_USD,
            }
            return (
                replace(
                    row,
                    decision="WAIT",
                    theoretical_entry_direction="WAIT",
                    theoretical_entry_status=wait_status,
                    theoretical_entry_price=None,
                    theoretical_entry_reason=wait_reason,
                    active_model=f"M24 | {entry_role}",
                    reason=wait_reason,
                    lab_parameters=wait_parameters,
                    research_plan_status=wait_status,
                    research_plan_reason=wait_reason,
                ),
                replace(
                    plan,
                    direction="WAIT",
                    entry_price=None,
                    stop=None,
                    target=None,
                    status=wait_status,
                    reason=wait_reason,
                    invalid_reason=wait_status,
                    invalid_fields=("m24_structural_target",),
                    stop_management_parameters=wait_parameters,
                ),
            )
        reentry_gate = None
        if is_reentry:
            opportunity_candle = str(entry_decision.closed_candle_time or "N/D")
            opportunity_key = (
                f"{entry_role}|{direction}|{opportunity_candle}|{active_order_type}"
            )
            reentry_gate = evaluate_model24_reentry_opportunity(
                source,
                direction,
                opportunity_key,
            )
            if not reentry_gate.allowed:
                wait_parameters = {
                    **source_parameters,
                    "source_operational_model": source,
                    "m24_entry_role": entry_role,
                    "m24_reentry_position": True,
                    "m24_reentry_opportunity_key": opportunity_key,
                    "m24_reentry_gate_status": reentry_gate.status,
                    "m24_blocked_reentry_opportunity_key": (
                        reentry_gate.blocked_opportunity_key
                    ),
                    "full_exit_usd": MODEL_24_FULL_EXIT_USD,
                }
                wait_reason = f"M24/{source_label}: {reentry_gate.reason}"
                return (
                    replace(
                        row,
                        decision="WAIT",
                        theoretical_entry_direction="WAIT",
                        theoretical_entry_status=reentry_gate.status,
                        theoretical_entry_price=None,
                        theoretical_entry_reason=wait_reason,
                        active_model=f"M24 | {entry_role}",
                        reason=wait_reason,
                        lab_alpha_id=MODEL_24_ALPHA_ID,
                        lab_alpha_version=MODEL_24_ALPHA_VERSION,
                        beta_id=MODEL_24_BETA_ID,
                        beta_version=MODEL_24_BETA_VERSION,
                        lab_parameters=wait_parameters,
                        research_plan_status=reentry_gate.status,
                        research_plan_reason=wait_reason,
                    ),
                    replace(
                        plan,
                        direction="WAIT",
                        entry_price=None,
                        stop=None,
                        target=None,
                        status=reentry_gate.status,
                        reason=wait_reason,
                        invalid_reason=reentry_gate.status,
                        invalid_fields=("m24_first_reentry_after_extreme",),
                        stop_management_parameters=wait_parameters,
                    ),
                )
        if entry_role == "INITIAL" and not structural_target_valid:
            wait_status = "M24_INITIAL_AGUARDA_PROJECAO_FIBONACCI_100_VALIDA"
            wait_reason = (
                f"M24/{source_label}: perna estrutural anterior ausente; "
                "TP Fibonacci de 100% e obrigatorio e nao possui fallback fixo."
            )
            wait_parameters = {
                **source_parameters,
                "source_operational_model": source,
                "m24_entry_role": entry_role,
                "m24_individual_target_enabled": False,
                "m24_initial_target_source": MODEL_24_SETUP.initial_target_source,
                "full_exit_usd": MODEL_24_FULL_EXIT_USD,
            }
            return (
                replace(
                    row,
                    decision="WAIT",
                    theoretical_entry_direction="WAIT",
                    theoretical_entry_status=wait_status,
                    theoretical_entry_price=None,
                    theoretical_entry_reason=wait_reason,
                    active_model=f"M24 | {entry_role}",
                    reason=wait_reason,
                    lab_parameters=wait_parameters,
                    research_plan_status=wait_status,
                    research_plan_reason=wait_reason,
                ),
                replace(
                    plan,
                    direction="WAIT",
                    entry_price=None,
                    stop=None,
                    target=None,
                    status=wait_status,
                    reason=wait_reason,
                    invalid_reason=wait_status,
                    invalid_fields=("m24_initial_fibonacci_target",),
                    stop_management_parameters=wait_parameters,
                ),
            )
        parameters = {
            **source_parameters,
            "source_operational_model": source,
            "source_model_label": source_label,
            "source_stop_management": MODEL_24_EXIT_POLICY,
            "source_beta_id": MODEL_24_BETA_ID,
            "source_beta_version": MODEL_24_BETA_VERSION,
            "source_beta_mode": "SOURCE_EXIT_PLUS_BASKET_1000",
            "active_entry_order_type": active_order_type,
            "m24_entry_role": entry_role,
            "m24_initial_volume": MODEL_24_INITIAL_VOLUME,
            "m24_reentry_volume": MODEL_24_REENTRY_VOLUME,
            "m24_continuation_volume": MODEL_24_CONTINUATION_VOLUME,
            "m24_lateralization_volume": MODEL_24_LATERALIZATION_VOLUME,
            "execution_volume": (
                MODEL_24_INITIAL_VOLUME
                if entry_role == "INITIAL"
                else MODEL_24_CONTINUATION_VOLUME
                if is_continuation
                else MODEL_24_REENTRY_VOLUME
            ),
            "m24_reentry_position": is_reentry,
            "m24_continuation_position": is_continuation,
            "m24_micro_pivot_stop_enabled": (
                is_reentry or entry_role == "INITIAL"
            ),
            "m24_initial_stop_from_micro_pivot": (
                entry_role == "INITIAL"
                and MODEL_24_SETUP.initial_requires_micro_pivot
            ),
            "m24_initial_micro_pivot_trailing_enabled": (
                entry_role == "INITIAL"
            ),
            "m24_initial_structure_break_trailing_enabled": (
                entry_role == "INITIAL"
            ),
            "m24_initial_sma20_trailing_enabled": False,
            "m24_initial_stop_source": (
                MODEL_24_SETUP.initial_stop_source
                if entry_role == "INITIAL"
                else MODEL_24_SETUP.continuation_stop_source
                if is_continuation
                else MODEL_24_SETUP.reentry_stop_source
            ),
            "m24_stop_source": (
                MODEL_24_SETUP.initial_stop_source
                if entry_role == "INITIAL"
                else MODEL_24_SETUP.continuation_stop_source
                if is_continuation
                else MODEL_24_SETUP.reentry_stop_source
            ),
            "m24_initial_trailing_source": MODEL_24_SETUP.initial_trailing_source,
            "m24_reentry_target_source": MODEL_24_SETUP.reentry_target_source,
            "m24_micro_pivot_maximum_age": (
                MODEL_24_SETUP.reentry_micro_pivot_maximum_age
            ),
            "m24_micro_pivot_time": (
                entry_decision.micro_swing_time
                if is_reentry or entry_role == "INITIAL"
                else "N/D"
            ),
            "m24_continuation_previous_candle_stop_enabled": is_continuation,
            "m24_continuation_sma20_trailing_enabled": False,
            "m24_continuation_previous_candle_time": (
                entry_decision.micro_swing_time if is_continuation else "N/D"
            ),
            "m24_structural_target_price": (
                structural_target if structural_target_valid else None
            ),
            "m24_structural_target_time": (
                entry_decision.structural_target_time
                if structural_target_valid
                else "N/D"
            ),
            "m24_previous_candle_trailing_enabled": False,
            "m24_individual_target_enabled": individual_target_valid,
            "m24_initial_target_source": MODEL_24_SETUP.initial_target_source,
            "m24_initial_fibonacci_projection": (
                MODEL_24_SETUP.initial_target_fibonacci_projection
            ),
            "m24_initial_fibonacci_target_price": (
                structural_target
                if entry_role == "INITIAL" and structural_target_valid
                else None
            ),
            "m24_initial_target_distance": (
                MODEL_24_SETUP.initial_target_distance
            ),
            "m24_continuation_target_distance": (
                MODEL_24_SETUP.continuation_target_distance
            ),
            "m24_target_distance": (
                fixed_target_distance if fixed_target_distance > 0.0 else None
            ),
            "m24_continuation_target_exit_confirmed": (
                continuation_target_exit_confirmed if is_continuation else False
            ),
            "m24_continuation_source_target": (
                continuation_watch.get("target_price")
                if is_continuation
                else None
            ),
            "m24_filter_status": filter_reason,
            "m24_reentry_gate_status": (
                reentry_gate.status if reentry_gate is not None else "N/A"
            ),
            "indicator_source": OPERATIONAL_INDICATOR_SOURCE,
            "indicator_closed_candle_time": candle_time,
            "m24_entry_signal_candle_time": candle_time,
            "m24_initial_rsi50_exit_wait_closed_candles": (
                MODEL_24_SETUP.initial_rsi50_exit_wait_closed_candles
            ),
            "full_exit_usd": MODEL_24_FULL_EXIT_USD,
        }
        transformed_plan = replace(
            plan,
            direction=direction,
            entry_price=entry,
            stop=stop,
            target=individual_target if individual_target_valid else 0.0,
            risk_reward=(
                abs(individual_target - entry) / risk
                if individual_target_valid and risk > 0.0
                else 0.0
            ),
            risk_pips=risk,
            reward_pips=(
                abs(individual_target - entry)
                if individual_target_valid
                else 0.0
            ),
            reward_percent=0.0,
            status="PLANO_VALIDO",
            reason=reason,
            invalid_reason="",
            invalid_fields=(),
            stop_reason=(
                "SL um pip alem da extremidade do candle M5 que cruzou a SMA20."
                if entry_role == "INITIAL"
                else (
                    "SL da CONTINUATION no extremo do ultimo M5 fechado; "
                    "acompanha o mesmo extremo a cada novo candle, somente a favor."
                )
                if is_continuation
                else (
                    "SL da reentrada um pip alem do micro-pivo M5 confirmado 1+1."
                )
            ),
            target_reason=(
                "TP da reentrada pela projecao Fibonacci de 100% da ultima "
                "perna estrutural completa anterior."
                if is_reentry and structural_target_valid
                else (
                    "TP INITIAL pela projecao Fibonacci de 100% da ultima perna "
                    "estrutural completa, projetada a partir da entrada."
                )
                if entry_role == "INITIAL"
                else "CONTINUATION sem TP; BUY sai no RSI70 e SELL no RSI30."
            ),
            stop_management=MODEL_24_EXIT_POLICY,
            stop_management_parameters=parameters,
            stop_management_reason=(
                "M24 usa o preco contra a SMA20 para a direcao e nao fecha por "
                "SMA20/SMA50; INITIAL espera dois M5 fechados antes de liberar "
                "o Full Exit RSI50; CONTINUATION usa SL pelo extremo de cada M5 "
                "fechado e Full Exit no RSI70/30; cesta em +US$1.000."
            ),
            exit_model=MODEL_24_BETA_VERSION,
            alpha_id=MODEL_24_ALPHA_ID,
            alpha_version=MODEL_24_ALPHA_VERSION,
            beta_id=MODEL_24_BETA_ID,
            beta_version=MODEL_24_BETA_VERSION,
            beta_mode="SOURCE_EXIT_PLUS_BASKET_1000",
            beta_reason=(
                "Saida RSI do M24 sem inversao SMA20/SMA50, mais Full Exit "
                "financeiro da cesta."
            ),
            source=MODEL_24_ENTRY_SOURCE,
        )
        transformed_row = replace(
            row,
            timeframe=MODEL_8_TIMEFRAME,
            lab_timeframe=MODEL_8_TIMEFRAME,
            last_price=entry_decision.last_price,
            last_candle_time=candle_time,
            trend=(
                "ALTA"
                if entry_decision.last_price is not None
                and entry_decision.sma20 is not None
                and entry_decision.last_price > entry_decision.sma20
                else "BAIXA"
                if entry_decision.last_price is not None
                and entry_decision.sma20 is not None
                and entry_decision.last_price < entry_decision.sma20
                else "INDEFINIDA"
            ),
            momentum=None,
            volatility=None,
            rsi=entry_decision.rsi14,
            short_average=entry_decision.sma20,
            long_average=entry_decision.sma50,
            mid_average=None,
            ema_fast=None,
            ema_mid=None,
            ema_slow=None,
            atr=entry_decision.atr14,
            support=None,
            resistance=None,
            swing_high=None,
            swing_low=None,
            decision=direction,
            theoretical_entry_direction=direction,
            theoretical_entry_status=(
                "ORDEM_STOP_TEORICA"
                if use_structural and active_order_type in {"BUY_STOP", "SELL_STOP"}
                else "SINAL_TEORICO"
            ),
            theoretical_entry_candle=candle_time,
            theoretical_entry_price=entry,
            theoretical_entry_reason=reason,
            active_model=f"M24 | {entry_role}",
            reason=reason,
            lab_alpha_id=MODEL_24_ALPHA_ID,
            lab_alpha_version=MODEL_24_ALPHA_VERSION,
            beta_id=MODEL_24_BETA_ID,
            beta_version=MODEL_24_BETA_VERSION,
            beta_mode="SOURCE_EXIT_PLUS_BASKET_1000",
            lab_parameters=parameters,
            lab_configuration_source=MODEL_24_ENTRY_SOURCE,
            research_plan_status="PLANO_VALIDO",
            research_plan_source=MODEL_24_ENTRY_SOURCE,
            research_plan_entry_price=entry,
            research_plan_stop=stop,
            research_plan_target=(
                individual_target if individual_target_valid else 0.0
            ),
            research_plan_risk_reward=(
                abs(individual_target - entry) / risk
                if individual_target_valid and risk > 0.0
                else 0.0
            ),
            research_plan_risk_pips=risk,
            research_plan_stop_management=MODEL_24_EXIT_POLICY,
            research_plan_stop_management_parameters=parameters,
            research_plan_reason=reason,
        )
        return transformed_row, transformed_plan

    def _mt5_model25_variant_from_source(
        self,
        row: DashboardMT5ForexSignalRowViewModel,
        plan: MT5ResearchTradePlan,
        *,
        source_operational_model: str,
    ) -> tuple[DashboardMT5ForexSignalRowViewModel, MT5ResearchTradePlan]:
        """Copia exatamente o plano de uma das sete fontes XAU para o M25."""
        source = str(source_operational_model or "").upper()
        if source not in MODEL_25_SOURCE_MODEL_IDS:
            reason = "M25 aceita somente M8, M10 e M18-M22 como fontes XAU."
            return (
                replace(
                    row,
                    decision="WAIT",
                    theoretical_entry_direction="WAIT",
                    theoretical_entry_status="M25_FONTE_FORA_DO_CONTRATO",
                    theoretical_entry_price=None,
                    theoretical_entry_reason=reason,
                    research_plan_status="M25_FONTE_FORA_DO_CONTRATO",
                    research_plan_reason=reason,
                ),
                replace(
                    plan,
                    direction="WAIT",
                    entry_price=None,
                    stop=None,
                    target=None,
                    status="M25_FONTE_FORA_DO_CONTRATO",
                    reason=reason,
                    invalid_reason="M25_FONTE_FORA_DO_CONTRATO",
                    invalid_fields=("source_operational_model",),
                ),
            )
        if str(row.pair or "").upper() != MODEL_8_SYMBOL:
            reason = "M25 opera exclusivamente XAUUSD/M5."
            return (
                replace(
                    row,
                    decision="WAIT",
                    theoretical_entry_direction="WAIT",
                    theoretical_entry_status="M25_PAR_FORA_DO_ESCOPO",
                    theoretical_entry_price=None,
                    theoretical_entry_reason=reason,
                    research_plan_status="M25_PAR_FORA_DO_ESCOPO",
                    research_plan_reason=reason,
                ),
                replace(
                    plan,
                    direction="WAIT",
                    entry_price=None,
                    stop=None,
                    target=None,
                    status="M25_PAR_FORA_DO_ESCOPO",
                    reason=reason,
                    invalid_reason="M25_PAR_FORA_DO_ESCOPO",
                    invalid_fields=("symbol",),
                ),
            )

        source_number = operational_model_number(source)
        source_label = f"M{source_number}" if source_number is not None else "N/D"
        parameters = dict(plan.stop_management_parameters or {})
        order_type = str(parameters.get("active_entry_order_type") or "MARKET").upper()
        role = "REENTRY" if order_type in {"BUY_STOP", "SELL_STOP"} else "INITIAL"

        target = float(plan.target or 0.0)
        parameters.update(
            {
                "source_operational_model": source,
                "source_model_label": source_label,
                "source_initial_stop": plan.stop,
                "source_target": plan.target,
                "source_exit_model": plan.exit_model,
                "source_stop_management": plan.stop_management,
                "source_stop_management_reason": plan.stop_management_reason,
                "source_beta_id": plan.beta_id,
                "source_beta_version": plan.beta_version,
                "source_beta_mode": plan.beta_mode,
                "m25_contract_version": MODEL_25_CONTRACT_VERSION,
                "m25_contract_fingerprint": MODEL_25_CONTRACT_FINGERPRINT,
                "m25_source_operational_model": source,
                "m25_entry_role": role,
                "m25_initial_volume": MODEL_25_INITIAL_VOLUME,
                "m25_reentry_volume": MODEL_25_REENTRY_VOLUME,
                "execution_volume": (
                    MODEL_25_REENTRY_VOLUME if role == "REENTRY" else MODEL_25_INITIAL_VOLUME
                ),
                "m25_reentry_position": role == "REENTRY",
                "m25_individual_target_enabled": target > 0.0,
                "full_exit_usd": MODEL_25_FULL_EXIT_USD,
            }
        )
        basket_plan = replace(
            plan,
            stop_management=MODEL_25_EXIT_POLICY,
            stop_management_parameters=parameters,
            stop_management_reason=(
                f"M25 preserva entrada, SL, TP e saida nativa do {source_label}; "
                "adiciona apenas o Full Exit coletivo em +US$1.000."
            ),
            stop_reason=f"M25 copiou o SL do {source_label}: {plan.stop_reason}",
            target_reason=f"M25 copiou o TP do {source_label}: {plan.target_reason}",
            exit_model=MODEL_25_BETA_VERSION,
            alpha_id=MODEL_25_ALPHA_ID,
            alpha_version=MODEL_25_ALPHA_VERSION,
            beta_id=MODEL_25_BETA_ID,
            beta_version=MODEL_25_BETA_VERSION,
            beta_mode="SOURCE_EXIT_PLUS_BASKET_1000",
            beta_reason=(
                f"Saida individual herdada do {source_label}; cesta M25 zera em "
                "+US$1.000 liquidos."
            ),
            source=MODEL_25_ENTRY_SOURCE,
            reason=f"M25 captou o plano executavel do {source_label}: {plan.reason}",
        )
        basket_row = replace(
            row,
            active_model=f"M25 <- {source_label} | {row.active_model}",
            reason=f"M25 captou a entrada valida do {source_label}. {row.reason}",
            lab_alpha_id=MODEL_25_ALPHA_ID,
            lab_alpha_version=MODEL_25_ALPHA_VERSION,
            beta_id=MODEL_25_BETA_ID,
            beta_version=MODEL_25_BETA_VERSION,
            beta_mode="SOURCE_EXIT_PLUS_BASKET_1000",
            lab_parameters=parameters,
            lab_configuration_source=MODEL_25_ENTRY_SOURCE,
            research_plan_source=MODEL_25_ENTRY_SOURCE,
            research_plan_entry_price=plan.entry_price,
            research_plan_stop=plan.stop,
            research_plan_target=plan.target,
            research_plan_risk_reward=plan.risk_reward,
            research_plan_stop_management=MODEL_25_EXIT_POLICY,
            research_plan_stop_management_parameters=parameters,
            research_plan_reason=(
                f"Entrada, SL e TP copiados do {source_label}; Full Exit M25 adicional."
            ),
        )
        return basket_row, basket_plan

    def model25_theoretical_entry_rows(self) -> list[dict[str, object]]:
        """Expoe as sete copias XAU do M25 usando o cache unico do ciclo."""
        forex = self.get_mt5_forex_signals()
        research = self._mt5_research_source_for_reports()
        active_models = self._active_mt5_research_models_by_market(research)
        active_rows = self._active_mt5_research_rows_by_market(research)
        result: list[dict[str, object]] = []
        for source_row in self._candidate_rows_for_demo_robot(forex, "TODOS"):
            pair = str(getattr(source_row, "pair", "") or "").upper()
            if pair != MODEL_8_SYMBOL:
                continue
            view_row = self._to_view_model_mt5_forex_signal_row(
                source_row,
                self._active_mt5_research_model_for_row(source_row, active_models, research),
                self._active_mt5_research_row_for_source_row(source_row, active_rows),
            )
            base_plan = self._mt5_research_trade_plan_for_view_row(view_row)
            for source_model in MODEL_25_SOURCE_MODEL_IDS:
                source_model_row, source_model_plan = self._mt5_apply_operational_model(
                    view_row,
                    base_plan,
                    operational_model=source_model,
                    allow_demo_forward_override=True,
                )
                model_row, model_plan = self._mt5_model25_variant_from_source(
                    source_model_row,
                    source_model_plan,
                    source_operational_model=source_model,
                )
                parameters = dict(model_plan.stop_management_parameters or {})
                status = str(model_plan.status or "")
                ready = (
                    status == "PLANO_VALIDO"
                    and str(model_row.decision or "").upper() in {"BUY", "SELL"}
                )
                result.append(
                    {
                        "Fonte": str(parameters.get("source_model_label") or "N/D"),
                        "Par": MODEL_8_SYMBOL,
                        "Timeframe": MODEL_25_TIMEFRAME,
                        "Envio": (
                            "PRONTO"
                            if ready
                            else f"AGUARDA: {status or 'SEM_SINAL'}"
                        ),
                        "Direcao": str(model_row.decision or "WAIT").upper(),
                        "Tipo": str(parameters.get("m25_entry_role") or "N/D"),
                        "Ordem": str(parameters.get("active_entry_order_type") or "N/D"),
                        "Entrada": model_plan.entry_price,
                        "SL": model_plan.stop,
                        "TP": model_plan.target,
                        "Contrato": (
                            f"{MODEL_25_CONTRACT_VERSION}/"
                            f"{MODEL_25_CONTRACT_FINGERPRINT}"
                        ),
                        "Motivo": str(model_plan.reason or model_row.reason or "N/D"),
                    }
                )
            break
        return result

    def _to_mt5_demo_trade_plan(
        self,
        row: DashboardMT5ForexSignalRowViewModel,
        plan: MT5ResearchTradePlan,
        operational_model: str | None = None,
    ) -> MT5DemoTradePlan:
        if (
            plan.status != "PLANO_VALIDO"
            or plan.entry_price is None
            or plan.stop is None
            or plan.target is None
        ):
            raise ValueError(
                "Plano MT5 Demo invalido: "
                f"modelo={operational_model or self.get_mt5_operational_model()} "
                f"par={row.pair} status={plan.status} "
                f"entrada={plan.entry_price} sl={plan.stop} tp={plan.target}."
            )
        return MT5DemoTradePlan(
            symbol=row.pair,
            timeframe=row.timeframe,
            entry_price=float(plan.entry_price),
            stop=float(plan.stop),
            target=float(plan.target),
            risk_reward=float(plan.risk_reward),
            source=plan.source,
            status=plan.status,
            stop_reason=plan.stop_reason,
            target_reason=plan.target_reason,
            exit_model=plan.exit_model,
            stop_management=plan.stop_management,
            stop_management_parameters=dict(plan.stop_management_parameters),
            alpha_id=plan.alpha_id,
            alpha_version=plan.alpha_version,
            beta_id=plan.beta_id,
            beta_version=plan.beta_version,
            beta_mode=plan.beta_mode,
            operational_model=str(
                operational_model or self.get_mt5_operational_model()
            ).upper(),
        )

    @observe_plans("SOURCE")
    def _mt5_apply_operational_model(
        self,
        row: DashboardMT5ForexSignalRowViewModel,
        plan: MT5ResearchTradePlan,
        operational_model: str | None = None,
        *,
        allow_demo_forward_override: bool = False,
    ) -> tuple[DashboardMT5ForexSignalRowViewModel, MT5ResearchTradePlan]:
        selected_model = str(
            operational_model or self.get_mt5_operational_model()
        ).upper()
        source_model = dynamic_exit_source_model(selected_model)
        if source_model is not None:
            source_row, source_plan = self._mt5_apply_operational_model(
                row,
                plan,
                operational_model=source_model,
                allow_demo_forward_override=allow_demo_forward_override,
            )
            return self._mt5_dynamic_exit_variant_from_source(
                source_row,
                source_plan,
                operational_model=selected_model,
            )
        if selected_model == MT5_OPERATIONAL_MODEL_1:
            return self._mt5_scoped_m1_plan(
                row,
                plan,
                model_id=selected_model,
                allowed_pairs=MODEL_1_FOREX_PAIRS,
                scope_label="M1_CORE_FOREX",
            )
        if selected_model == MT5_OPERATIONAL_MODEL_25:
            reason = "M25 exige uma fonte explicita entre M8, M10 e M18-M22."
            return (
                replace(
                    row,
                    decision="WAIT",
                    theoretical_entry_direction="WAIT",
                    theoretical_entry_status="M25_AGUARDA_FONTE_XAU",
                    theoretical_entry_price=None,
                    theoretical_entry_reason=reason,
                ),
                replace(
                    plan,
                    direction="WAIT",
                    entry_price=None,
                    stop=None,
                    target=None,
                    status="M25_AGUARDA_FONTE_XAU",
                    reason=reason,
                    invalid_reason="M25_AGUARDA_FONTE_XAU",
                    invalid_fields=("source_operational_model",),
                ),
            )
        if selected_model == MT5_OPERATIONAL_MODEL_3:
            return self._mt5_model3_xau_m5_plan(row, plan)
        if selected_model in MT5_LAB_OPERATIONAL_MODELS:
            return self._mt5_lab_operational_plan(
                row,
                plan,
                selected_model,
                allow_demo_forward_override=allow_demo_forward_override,
            )
        if selected_model == MT5_OPERATIONAL_MODEL_6:
            return self._mt5_scoped_m1_plan(
                row,
                plan,
                model_id=selected_model,
                allowed_pairs=MODEL_6_FOREX_EXPANSION_PAIRS,
                scope_label="M6_FOREX_EXPANSION",
            )
        if selected_model == MT5_OPERATIONAL_MODEL_7:
            return self._mt5_scoped_m1_plan(
                row,
                plan,
                model_id=selected_model,
                allowed_pairs=MODEL_7_ALTERNATIVE_MARKETS,
                scope_label="M7_XAU",
            )
        if selected_model == MT5_OPERATIONAL_MODEL_8:
            return self._mt5_model8_xau_m5_plan(row, plan)
        if selected_model == MT5_OPERATIONAL_MODEL_26:
            return self._mt5_model26_smart_money_plan(row, plan)
        if selected_model == MT5_OPERATIONAL_MODEL_27:
            mirrored = self._mt5_model27_mirror_plans(row, plan)
            return mirrored[0] if mirrored else (row, plan)
        if selected_model == MT5_OPERATIONAL_MODEL_28:
            return self._mt5_model28_adaptive_plan(row, plan)
        if selected_model in XAU_TREND_FILTER_MODEL_IDS:
            return self._mt5_xau_trend_filter_plan(
                row,
                plan,
                selected_model,
            )
        if selected_model in FOREX_SMA_RSI_MODEL_IDS:
            return self._mt5_forex_sma_rsi_plan(row, plan, selected_model)
        return row, plan

    def _mt5_forex_sma_rsi_plan(
        self,
        row: DashboardMT5ForexSignalRowViewModel,
        fallback_plan: MT5ResearchTradePlan,
        model_id: str,
    ) -> tuple[DashboardMT5ForexSignalRowViewModel, MT5ResearchTradePlan]:
        """Materializa M13-M17 por par sobre o cache M5 compartilhado."""
        spec = forex_sma_rsi_spec(model_id)
        pair = str(row.pair or "").upper()
        if spec is None:
            return row, fallback_plan
        candles = getattr(self.mt5_market_data_service, "latest_forex_candles", {})
        rows = list(candles.get((pair, FOREX_SMA_RSI_TIMEFRAME), []) or [])
        runtime = load_forex_sma_rsi_runtime_state(model_id, pair)
        decision = evaluate_forex_sma_rsi_entry(
            model_id, pair, rows,
            awaiting_reentry_side=str(runtime.get("entry_intent_side") or ""),
        )
        decision = self._block_seed_only_forex_m5_decision(decision, pair)
        parameters = forex_sma_rsi_parameters(model_id, pair)
        parameters["active_entry_order_type"] = decision.base.entry_order_type
        parameters.update(
            {
                "indicator_source": OPERATIONAL_INDICATOR_SOURCE,
                "indicator_generated_at": decision.base.current_candle_time,
                "indicator_closed_candle_time": decision.base.closed_candle_time,
            }
        )
        diagnostics = (
            f"SETUP={spec.setup}", f"SMA20={decision.base.sma20}",
            f"SMA50={decision.base.sma50}", f"RSI14={decision.base.rsi14}",
            f"ADX14={decision.adx14}", f"ATR14={decision.atr14}",
            f"DISTANCE_ATR={decision.distance_atr}",
            f"SMA50_SLOPE_ATR={decision.sma50_slope_atr}",
            f"ENTRY={decision.base.entry_order_type}",
        )
        common = dict(
            symbol=pair, timeframe=FOREX_SMA_RSI_TIMEFRAME, target=None,
            risk_reward=0.0, source=spec.source,
            stop_management=spec.stop_management,
            stop_management_parameters=parameters,
            alpha_id=spec.alpha_id, alpha_version=spec.alpha_version,
            beta_id=spec.beta_id, beta_version=spec.beta_version,
            beta_mode="FULL_EXIT_RSI70_30_CROSS_OR_SMA_INVERSION",
            diagnostics=diagnostics,
        )
        if not decision.ready:
            wait_plan = replace(
                fallback_plan, direction="WAIT", entry_price=None, stop=None,
                status=decision.status, reason=decision.reason,
                invalid_reason=decision.status, invalid_fields=("entry_trigger",),
                **common,
            )
            return replace(
                row, timeframe="M5", lab_timeframe="M5", decision="WAIT",
                theoretical_entry_direction="WAIT",
                theoretical_entry_status=decision.status,
                theoretical_entry_price=None,
                theoretical_entry_reason=decision.reason,
                active_model=f"M{spec.number}_SETUP_{spec.setup}_FOREX_M5",
                active_model_indicators=diagnostics, reason=decision.reason,
                lab_alpha_id=spec.alpha_id, lab_alpha_version=spec.alpha_version,
                beta_id=spec.beta_id, beta_version=spec.beta_version,
                beta_mode="FULL_EXIT_RSI70_30_CROSS_OR_SMA_INVERSION",
                lab_parameters=parameters, lab_configuration_source=spec.source,
                research_plan_status=decision.status,
                research_plan_source=spec.source,
                research_plan_reason=decision.reason,
                research_plan_diagnostics=diagnostics,
            ), wait_plan
        entry = float(decision.base.entry_price or 0.0)
        stop = float(decision.base.initial_stop or 0.0)
        risk = abs(entry - stop)
        trade_plan = MT5ResearchTradePlan(
            direction=decision.base.direction, entry_price=entry, stop=stop,
            target=0.0, risk_reward=0.0, stop_multiplier=0.0, exit_model=spec.beta_version,
            exit_score=0.0, exit_candidates=2, status="PLANO_VALIDO",
            risk_pips=risk, risk_percent=abs(risk / entry) if entry else 0.0,
            reward_pips=0.0, reward_percent=0.0,
            stop_reason="Um pip alem do ultimo pivo M5 confirmado 2+2.",
            target_reason="Sem TP fixo.",
            stop_management_reason="Full Exit RSI 70/30 ou inversao SMA.",
            beta_reason="Full Exit RSI 70/30 ou inversao SMA.",
            reason=decision.reason, rr_current=0.0, rr_minimum=0.0,
            certification_score=100.0, certification_grade="USER_DEFINED_DEMO",
            certification_status="USER_APPROVED_DEMO_RULE",
            certification_usage="Regra manual autorizada somente para MT5 Demo.",
            certification_demo_allowed=True,
            **{key: value for key, value in common.items() if key not in {"target", "risk_reward"}},
        )
        return replace(
            row, timeframe="M5", lab_timeframe="M5",
            decision=decision.base.direction,
            theoretical_entry_direction=decision.base.direction,
            theoretical_entry_status=("ORDEM_STOP_TEORICA" if decision.base.signal_kind == "REENTRY" else "SINAL_TEORICO"),
            theoretical_entry_candle=decision.base.closed_candle_time,
            theoretical_entry_price=entry, theoretical_entry_reason=decision.reason,
            active_model=f"M{spec.number}_SETUP_{spec.setup}_FOREX_M5",
            active_model_indicators=diagnostics, reason=decision.reason,
            short_average=decision.base.sma20, long_average=decision.base.sma50,
            lab_alpha_id=spec.alpha_id, lab_alpha_version=spec.alpha_version,
            beta_id=spec.beta_id, beta_version=spec.beta_version,
            beta_mode="FULL_EXIT_RSI70_30_CROSS_OR_SMA_INVERSION",
            lab_parameters=parameters, lab_configuration_source=spec.source,
            lab_confidence=1.0, lab_ict_score=100.0,
            lab_ict_grade="USER_DEFINED_DEMO", lab_ict_status="USER_APPROVED_DEMO_RULE",
            lab_ict_usage=trade_plan.certification_usage, lab_ict_demo_allowed=True,
            entry_filter_status="OK", entry_filter_parameter=f"SETUP_{spec.setup}",
            entry_filter_reading=decision.status, entry_filter_reason=decision.reason,
            research_plan_status="PLANO_VALIDO", research_plan_source=spec.source,
            research_plan_entry_price=entry, research_plan_stop=stop,
            research_plan_target=0.0, research_plan_risk_reward=0.0,
            research_plan_risk_pips=risk,
            research_plan_stop_management=spec.stop_management,
            research_plan_stop_management_parameters=parameters,
            research_plan_reason=decision.reason,
            research_plan_diagnostics=diagnostics,
        ), trade_plan

    def get_model3_entry_decision(self) -> Model3EntryDecision:
        """Avalia o M3 somente com o snapshot XAUUSD/M5 compartilhado."""
        candles = getattr(self.mt5_market_data_service, "latest_forex_candles", {})
        rows = (
            list(candles.get((MODEL_3_SYMBOL, MODEL_3_TIMEFRAME), []) or [
            ])[-OPERATIONAL_INDICATOR_RAW_CANDLES:]
            if isinstance(candles, dict)
            else []
        )
        decision = evaluate_model3_entry(rows)
        if self._supplemental_m5_is_seed_only(MODEL_3_SYMBOL):
            return replace(
                decision,
                direction="WAIT",
                status="M3_AQUECIDO_200_FECHADOS_AGUARDA_ATUALIZACAO_MT5",
                reason=(
                    "M3 possui 200 velas M5 fechadas para indicadores, mas aguarda "
                    "um candle atual confirmado pelo MT5 antes de operar."
                ),
                entry_price=None,
                initial_stop=None,
            )
        return decision

    def _get_model26_entry_decision(self) -> Model26Decision:
        """Compatibilidade para consumidores que exibem uma unica rota M26."""
        return self._get_model26_entry_decisions()[0]

    def _get_model26_entry_decisions(self) -> tuple[Model26Decision, ...]:
        """Avalia todas as rotas M26 no snapshot compartilhado XAUUSD/M5."""
        candles = getattr(self.mt5_market_data_service, "latest_forex_candles", {})
        rows = list(candles.get((MODEL_26_SYMBOL, MODEL_26_TIMEFRAME), []) or [])[
            -OPERATIONAL_INDICATOR_RAW_CANDLES:
        ]
        exhaustion_state = update_model26_exhaustion_state(rows)
        return evaluate_model26_entries(
            rows,
            exhaustion_state=exhaustion_state,
        )

    def get_model8_entry_decision(self) -> Model8EntryDecision:
        """Avalia M8 sobre 200 velas XAUUSD/M5 fechadas mais a vela atual."""
        candles = getattr(self.mt5_market_data_service, "latest_forex_candles", {})
        rows = (
            list(candles.get((MODEL_8_SYMBOL, MODEL_8_TIMEFRAME), []) or [
            ])[-OPERATIONAL_INDICATOR_RAW_CANDLES:]
            if isinstance(candles, dict)
            else []
        )
        state = load_model8_runtime_state()
        decision = evaluate_model8_entry(
            rows,
            awaiting_reentry_side=str(state.get("entry_intent_side") or ""),
        )
        if self._supplemental_m5_is_seed_only(MODEL_8_SYMBOL):
            return replace(
                decision, direction="WAIT",
                status="M8_AQUECIDO_200_FECHADOS_AGUARDA_ATUALIZACAO_MT5",
                reason=(
                    "M8 possui 200 velas fechadas locais, mas aguarda lote completo "
                    "e atual do MT5 antes de calcular/liberar entrada."
                ),
                signal_kind="NONE", entry_order_type="NONE",
                entry_price=None, initial_stop=None,
            )
        return decision

    def get_xau_trend_filter_entry_decision(self, model_id: str):
        """Avalia M9-M12 e M18-M22 no snapshot XAUUSD/M5 compartilhado."""
        if trend_filter_spec(model_id) is None:
            raise ValueError(f"Modelo XAU/M5 desconhecido: {model_id}")
        candles = getattr(self.mt5_market_data_service, "latest_forex_candles", {})
        rows = (
            list(candles.get((MODEL_8_SYMBOL, MODEL_8_TIMEFRAME), []) or [
            ])[-OPERATIONAL_INDICATOR_RAW_CANDLES:]
            if isinstance(candles, dict)
            else []
        )
        runtime = load_model8_runtime_state(operational_model=model_id)
        decision = evaluate_xau_trend_filter_entry(
            model_id, rows,
            awaiting_reentry_side=str(runtime.get("entry_intent_side") or ""),
        )
        if model_id in XAU_IMPROVED_REENTRY_MODEL_IDS and decision.base.direction in {
            "BUY",
            "SELL",
        }:
            cycle_side = str(runtime.get("signal_cycle_side") or "").upper()
            if cycle_side != decision.base.direction:
                runtime = update_model8_runtime_state(
                    operational_model=model_id,
                    signal_cycle_side=decision.base.direction,
                    initial_entry_consumed=False,
                    reentry_consumed=False,
                    entry_intent_side="",
                    entry_intent_kind="",
                )
                decision = evaluate_xau_trend_filter_entry(model_id, rows)
            is_reentry = decision.base.entry_order_type in {"BUY_STOP", "SELL_STOP"}
            blocked = (
                False
                if is_reentry
                else bool(runtime.get("initial_entry_consumed"))
            )
            if blocked:
                stage = "REENTRADA" if is_reentry else "ENTRADA_INICIAL"
                status = f"M{trend_filter_spec(model_id).number}_{stage}_JA_CONSUMIDA"
                reason = (
                    f"{stage.replace('_', ' ').title()} ja executada neste ciclo; "
                    "aguardando nova direcao SMA/RSI para rearmar o modelo."
                )
                decision = replace(
                    decision,
                    base=replace(
                        decision.base,
                        direction="WAIT",
                        status=status,
                        reason=reason,
                        signal_kind="NONE",
                        entry_order_type="NONE",
                        entry_price=None,
                        initial_stop=None,
                    ),
                    filter_allowed=False,
                    status=status,
                    reason=reason,
                )
        if self._supplemental_m5_is_seed_only(MODEL_8_SYMBOL):
            spec = trend_filter_spec(model_id)
            status = f"M{spec.number}_AQUECIDO_200_FECHADOS_AGUARDA_ATUALIZACAO_MT5"
            reason = "Aguardando 200 velas M5 fechadas e a vela atual do MT5."
            return replace(
                decision,
                base=replace(
                    decision.base, direction="WAIT", status=status, reason=reason,
                    signal_kind="NONE", entry_order_type="NONE",
                    entry_price=None, initial_stop=None,
                ),
                filter_allowed=False, status=status, reason=reason,
                failed_filters=tuple(
                    dict.fromkeys((*decision.failed_filters, "LIVE_CLOSED_CANDLES_200"))
                ),
            )
        return decision

    def _supplemental_m5_is_seed_only(self, pair: str) -> bool:
        keys = getattr(
            self.mt5_market_data_service,
            "supplemental_forex_seed_only_keys",
            set(),
        )
        return (str(pair).upper(), "M5") in set(keys or set())

    def _block_seed_only_forex_m5_decision(self, decision, pair: str):
        if not self._supplemental_m5_is_seed_only(pair):
            return decision
        spec = forex_sma_rsi_spec(decision.model_id)
        status = (
            f"M{spec.number}_AQUECIDO_200_FECHADOS_AGUARDA_ATUALIZACAO_MT5"
            if spec is not None
            else "AQUECIDO_200_FECHADOS_AGUARDA_ATUALIZACAO_MT5"
        )
        reason = (
            f"{str(pair).upper()} possui 200 velas M5 fechadas para indicadores, "
            "mas aguarda candle atual confirmado pelo MT5 antes de operar."
        )
        return replace(
            decision,
            base=replace(
                decision.base,
                direction="WAIT",
                status=status,
                reason=reason,
                signal_kind="NONE",
                entry_order_type="NONE",
                entry_price=None,
                initial_stop=None,
            ),
            filter_allowed=False,
            status=status,
            reason=reason,
            failed_filters=tuple(
                dict.fromkeys((*decision.failed_filters, "LIVE_CANDLE"))
            ),
        )

    def get_xau_m5_operational_decision_snapshot(
        self,
    ) -> dict[tuple[str, str], object]:
        """Expoe os modelos XAU ativos calculados sobre o cache M5 do ciclo."""
        selected = set(self._mt5_entry_source_models_to_evaluate())
        active = selected.intersection(
            {
                MT5_OPERATIONAL_MODEL_3,
                MT5_OPERATIONAL_MODEL_8,
                MT5_OPERATIONAL_MODEL_10,
                MT5_OPERATIONAL_MODEL_26,
                *XAU_TREND_FILTER_MODEL_IDS,
            }
        )
        decisions: dict[tuple[str, str], object] = {}
        decisions[("__XAU_M5__", "CANDLE_COUNT")] = len(
            list(getattr(self.mt5_market_data_service, "latest_forex_candles", {}).get(
                (MODEL_8_SYMBOL, MODEL_8_TIMEFRAME), [],
            ) or [])[-OPERATIONAL_INDICATOR_RAW_CANDLES:]
        )
        decisions[("__XAU_M1__", "CANDLE_COUNT")] = len(
            list(getattr(self.mt5_market_data_service, "latest_forex_candles", {}).get(
                (MODEL_26_SYMBOL, MODEL_26_TIMEFRAME), [],
            ) or [])[-OPERATIONAL_INDICATOR_RAW_CANDLES:]
        )
        if MT5_OPERATIONAL_MODEL_3 in active:
            decisions[(MT5_OPERATIONAL_MODEL_3, MODEL_3_SYMBOL)] = (
                self.get_model3_entry_decision()
            )
        if MT5_OPERATIONAL_MODEL_8 in active:
            decisions[(MT5_OPERATIONAL_MODEL_8, MODEL_8_SYMBOL)] = (
                self.get_model8_entry_decision()
            )
        if MT5_OPERATIONAL_MODEL_26 in active:
            decisions[(MT5_OPERATIONAL_MODEL_26, MODEL_26_SYMBOL)] = (
                self._get_model26_entry_decisions()
            )
        for model_id in XAU_TREND_FILTER_MODEL_IDS:
            if model_id in active:
                decisions[(model_id, MODEL_8_SYMBOL)] = (
                    self.get_xau_trend_filter_entry_decision(model_id)
                )
        return decisions

    def get_forex_m5_sma_rsi_decision_snapshot(
        self,
    ) -> dict[tuple[str, str], object]:
        """Publica M13-M17 e a contagem da janela M5 do mesmo ciclo."""
        active = set(self._mt5_entry_source_models_to_evaluate()).intersection(
            FOREX_SMA_RSI_MODEL_IDS
        )
        candles_by_market = getattr(self.mt5_market_data_service, "latest_forex_candles", {})
        if not isinstance(candles_by_market, dict):
            candles_by_market = {}
        decisions: dict[tuple[str, str], object] = {}
        for pair in FOREX_SMA_RSI_PAIRS:
            rows = list(
                candles_by_market.get((pair, FOREX_SMA_RSI_TIMEFRAME), []) or []
            )[-OPERATIONAL_INDICATOR_RAW_CANDLES:]
            decisions[("__FOREX_M5__", pair)] = len(rows)
            for model_id in active:
                runtime = load_forex_sma_rsi_runtime_state(model_id, pair)
                decisions[(model_id, pair)] = evaluate_forex_sma_rsi_entry(
                    model_id, pair, rows,
                    awaiting_reentry_side=str(runtime.get("entry_intent_side") or ""),
                )
                decisions[(model_id, pair)] = self._block_seed_only_forex_m5_decision(
                    decisions[(model_id, pair)], pair,
                )
        return decisions

    def _mt5_model3_xau_m5_plan(
        self,
        row: DashboardMT5ForexSignalRowViewModel,
        fallback_plan: MT5ResearchTradePlan,
    ) -> tuple[DashboardMT5ForexSignalRowViewModel, MT5ResearchTradePlan]:
        """Materializa o M3: direcao e reversao pelo RSI14 em torno de 50."""
        pair = str(row.pair or "").upper()
        if pair != MODEL_3_SYMBOL:
            reason = f"M3 opera exclusivamente {MODEL_3_SYMBOL}."
            return (
                replace(
                    row,
                    decision="WAIT",
                    timeframe=MODEL_3_TIMEFRAME,
                    theoretical_entry_direction="WAIT",
                    theoretical_entry_status="PAIR_OUTSIDE_MODEL_SCOPE",
                    theoretical_entry_price=None,
                    theoretical_entry_reason=reason,
                    research_plan_status="PAIR_OUTSIDE_MODEL_SCOPE",
                    research_plan_reason=reason,
                ),
                replace(
                    fallback_plan,
                    status="PAIR_OUTSIDE_MODEL_SCOPE",
                    entry_price=None,
                    stop=None,
                    target=None,
                    reason=reason,
                    invalid_reason="PAIR_OUTSIDE_MODEL_SCOPE",
                    invalid_fields=("symbol",),
                ),
            )

        decision = self.get_model3_entry_decision()
        parameters = model3_parameters()
        parameters["active_entry_order_type"] = "MARKET"
        diagnostics = (
            f"RSI14={decision.rsi14 if decision.rsi14 is not None else 'N/D'}",
            "RSI_LEVEL=50",
            f"LAST_SWING={decision.last_swing_price or 'N/D'}",
            "ENTRY=MARKET",
            "TAKE_PROFIT=DISABLED",
            "REVERSE_AFTER_FULL_EXIT=ENABLED",
        )
        common_plan = dict(
            symbol=MODEL_3_SYMBOL,
            timeframe=MODEL_3_TIMEFRAME,
            target=None,
            risk_reward=0.0,
            source="MODEL_3_MANUAL_RULE",
            stop_management=MODEL_3_STOP_MANAGEMENT,
            stop_management_parameters=parameters,
            alpha_id=MODEL_3_ALPHA_ID,
            alpha_version=MODEL_3_ALPHA_VERSION,
            beta_id=MODEL_3_BETA_ID,
            beta_version=MODEL_3_BETA_VERSION,
            beta_mode=MODEL_3_BETA_MODE,
            diagnostics=diagnostics,
        )
        if not decision.ready:
            wait_plan = replace(
                fallback_plan,
                direction="WAIT",
                entry_price=None,
                stop=None,
                status=decision.status,
                reason=decision.reason,
                invalid_reason=decision.status,
                invalid_fields=("entry_trigger",),
                **common_plan,
            )
            return (
                replace(
                    row,
                    timeframe=MODEL_3_TIMEFRAME,
                    lab_timeframe=MODEL_3_TIMEFRAME,
                    last_candle_time=decision.current_candle_time,
                    decision="WAIT",
                    theoretical_entry_direction="WAIT",
                    theoretical_entry_status=decision.status,
                    theoretical_entry_candle=decision.closed_candle_time,
                    theoretical_entry_price=None,
                    theoretical_entry_reason=decision.reason,
                    active_model="M3_XAU_M5_RSI14_FLIP",
                    active_model_indicators=diagnostics,
                    reason=decision.reason,
                    lab_alpha_id=MODEL_3_ALPHA_ID,
                    lab_alpha_version=MODEL_3_ALPHA_VERSION,
                    beta_id=MODEL_3_BETA_ID,
                    beta_version=MODEL_3_BETA_VERSION,
                    beta_mode=MODEL_3_BETA_MODE,
                    lab_parameters=parameters,
                    lab_configuration_source="MODEL_3_MANUAL_RULE",
                    research_plan_status=decision.status,
                    research_plan_source="MODEL_3_MANUAL_RULE",
                    research_plan_reason=decision.reason,
                    research_plan_diagnostics=diagnostics,
                ),
                wait_plan,
            )

        entry = float(decision.entry_price or 0.0)
        stop = float(decision.initial_stop or 0.0)
        risk = abs(entry - stop)
        plan = MT5ResearchTradePlan(
            direction=decision.direction,
            entry_price=entry,
            stop=stop,
            target=0.0,
            risk_reward=0.0,
            stop_multiplier=0.0,
            exit_model=MODEL_3_BETA_VERSION,
            exit_score=0.0,
            exit_candidates=2,
            status="PLANO_VALIDO",
            risk_pips=risk,
            reward_pips=0.0,
            risk_percent=abs(risk / entry) if entry else 0.0,
            reward_percent=0.0,
            stop_reason="0,01 alem do ultimo fundo/topo M5 confirmado (pivo 2+2).",
            target_reason="M3 nao usa TP fixo.",
            stop_management_reason="Full exit quando o RSI14 fecha no lado oposto de 50; depois inverte.",
            beta_reason="Full exit e inversao pelo nivel RSI14=50 no M5 fechado.",
            source="MODEL_3_MANUAL_RULE",
            reason=decision.reason,
            rr_current=0.0,
            rr_minimum=0.0,
            certification_score=100.0,
            certification_grade="USER_DEFINED_DEMO",
            certification_status="USER_APPROVED_DEMO_RULE",
            certification_usage="Regra manual autorizada exclusivamente para MT5 Demo.",
            certification_demo_allowed=True,
            **{
                key: value
                for key, value in common_plan.items()
                if key not in {"target", "risk_reward", "source"}
            },
        )
        return (
            replace(
                row,
                timeframe=MODEL_3_TIMEFRAME,
                lab_timeframe=MODEL_3_TIMEFRAME,
                last_candle_time=decision.current_candle_time,
                decision=decision.direction,
                theoretical_entry_direction=decision.direction,
                theoretical_entry_status="SINAL_TEORICO",
                theoretical_entry_candle=decision.closed_candle_time,
                theoretical_entry_price=entry,
                theoretical_entry_reason=decision.reason,
                active_model="M3_XAU_M5_RSI14_FLIP",
                active_model_indicators=diagnostics,
                active_model_score=1.0,
                reason=decision.reason,
                swing_low=(
                    decision.last_swing_price
                    if decision.direction == "BUY"
                    else row.swing_low
                ),
                swing_high=(
                    decision.last_swing_price
                    if decision.direction == "SELL"
                    else row.swing_high
                ),
                lab_alpha_id=MODEL_3_ALPHA_ID,
                lab_alpha_version=MODEL_3_ALPHA_VERSION,
                beta_id=MODEL_3_BETA_ID,
                beta_version=MODEL_3_BETA_VERSION,
                beta_mode=MODEL_3_BETA_MODE,
                beta_reason=plan.beta_reason,
                lab_parameters=parameters,
                lab_configuration_source="MODEL_3_MANUAL_RULE",
                lab_confidence=1.0,
                lab_ict_score=100.0,
                lab_ict_grade="USER_DEFINED_DEMO",
                lab_ict_status="USER_APPROVED_DEMO_RULE",
                lab_ict_usage=plan.certification_usage,
                lab_ict_demo_allowed=True,
                entry_filter_status="OK",
                entry_filter_parameter="M3_RSI14_LEVEL_50",
                entry_filter_reading=decision.status,
                entry_filter_reason=decision.reason,
                research_plan_status="PLANO_VALIDO",
                research_plan_source="MODEL_3_MANUAL_RULE",
                research_plan_entry_price=entry,
                research_plan_stop=stop,
                research_plan_target=0.0,
                research_plan_risk_reward=0.0,
                research_plan_risk_pips=risk,
                research_plan_stop_management=MODEL_3_STOP_MANAGEMENT,
                research_plan_stop_management_parameters=parameters,
                research_plan_reason=decision.reason,
                research_plan_diagnostics=diagnostics,
            ),
            plan,
        )

    def _mt5_model28_adaptive_plan(
        self,
        row: DashboardMT5ForexSignalRowViewModel,
        fallback_plan: MT5ResearchTradePlan,
    ) -> tuple[DashboardMT5ForexSignalRowViewModel, MT5ResearchTradePlan]:
        """Materializa o padrao causal escolhido ao vivo como ordem MT5 Demo."""

        pair = str(row.pair or "").upper()
        try:
            selection = self.get_model28_live_selection(pair)
        except TypeError:
            # Compatibilidade com adaptadores/test doubles anteriores ao multiativo.
            selection = self.get_model28_live_selection()
        runtime = getattr(self, "model28_shadow_runtime", None)
        active_markets = (
            set(runtime.active_markets())
            if runtime is not None and hasattr(runtime, "active_markets")
            else {(MODEL_28_SYMBOL, MODEL_28_TIMEFRAME)}
        )
        if (pair, MODEL_28_TIMEFRAME) not in active_markets:
            reason = f"M28 ainda nao possui contrato adaptativo para {pair}/{MODEL_28_TIMEFRAME}."
            return (
                replace(
                    row,
                    timeframe=MODEL_28_TIMEFRAME,
                    decision="WAIT",
                    theoretical_entry_direction="WAIT",
                    theoretical_entry_status="M28_PAIR_OUTSIDE_SCOPE",
                    theoretical_entry_price=None,
                    theoretical_entry_reason=reason,
                ),
                replace(
                    fallback_plan,
                    symbol=pair,
                    timeframe=MODEL_28_TIMEFRAME,
                    direction="WAIT",
                    entry_price=None,
                    stop=None,
                    target=None,
                    status="M28_PAIR_OUTSIDE_SCOPE",
                    reason=reason,
                    invalid_reason="M28_PAIR_OUTSIDE_SCOPE",
                    invalid_fields=("symbol",),
                ),
            )
        context_sync = self._model28_context_check(pair, selection)
        if not context_sync.ready:
            reason = "M28 aguarda contexto M5 sincronizado: " + context_sync.reason
            parameters = dict(fallback_plan.stop_management_parameters or {})
            parameters.update(context_sync.audit())
            return (
                replace(
                    row, timeframe=MODEL_28_TIMEFRAME, decision="WAIT",
                    theoretical_entry_direction="WAIT",
                    theoretical_entry_status="M28_CONTEXT_WAITING",
                    theoretical_entry_price=None, theoretical_entry_reason=reason,
                    active_model="M28_PATTERN_MINER_ADAPTIVE", reason=reason,
                ),
                replace(
                    fallback_plan, symbol=pair, timeframe=MODEL_28_TIMEFRAME,
                    direction="WAIT", entry_price=None, stop=None, target=None,
                    status="M28_CONTEXT_WAITING", reason=reason,
                    invalid_reason="M28_CONTEXT_WAITING",
                    invalid_fields=("m28_context",),
                    stop_management_parameters=parameters,
                ),
            )
        if selection is None:
            reason = (
                f"M28 monitorando {pair}/{MODEL_28_TIMEFRAME}: nenhum contrato ranqueado concluiu "
                "a sequencia causal no ultimo candle fechado."
            )
            return (
                replace(
                    row,
                    timeframe=MODEL_28_TIMEFRAME,
                    decision="WAIT",
                    theoretical_entry_direction="WAIT",
                    theoretical_entry_status="M28_AGUARDA_PADRAO_RANQUEADO",
                    theoretical_entry_price=None,
                    theoretical_entry_reason=reason,
                    active_model="M28_PATTERN_MINER_ADAPTIVE",
                    reason=reason,
                ),
                replace(
                    fallback_plan,
                    symbol=pair,
                    timeframe=MODEL_28_TIMEFRAME,
                    direction="WAIT",
                    entry_price=None,
                    stop=None,
                    target=None,
                    status="M28_AGUARDA_PADRAO_RANQUEADO",
                    reason=reason,
                    invalid_reason="M28_AGUARDA_PADRAO_RANQUEADO",
                    invalid_fields=("pattern_occurrence",),
                ),
            )

        direction = str(selection.direction or "").upper()
        reference_entry = float(selection.entry_reference)
        reference_stop = float(selection.stop_reference)
        reference_target = float(selection.target_reference)
        stop_distance = abs(reference_entry - reference_stop)
        target_distance = abs(reference_target - reference_entry)
        entry = self._positive_float(row.last_price, reference_entry)
        if direction == "BUY":
            stop = entry - stop_distance
            target = entry + target_distance
        else:
            stop = entry + stop_distance
            target = entry - target_distance
        geometry_valid = (
            stop_distance > 0.0
            and target_distance > 0.0
            and (
                (direction == "BUY" and stop < entry < target)
                or (direction == "SELL" and target < entry < stop)
            )
        )
        if not geometry_valid:
            reason = "M28 rejeitou geometria incoerente do padrao selecionado."
            return (
                replace(
                    row,
                    timeframe=MODEL_28_TIMEFRAME,
                    decision="WAIT",
                    theoretical_entry_direction="WAIT",
                    theoretical_entry_status="M28_GEOMETRIA_INVALIDA",
                    theoretical_entry_price=None,
                    theoretical_entry_reason=reason,
                ),
                replace(
                    fallback_plan,
                    symbol=pair,
                    timeframe=MODEL_28_TIMEFRAME,
                    direction="WAIT",
                    entry_price=None,
                    stop=None,
                    target=None,
                    status="M28_GEOMETRIA_INVALIDA",
                    reason=reason,
                    invalid_reason="M28_GEOMETRIA_INVALIDA",
                    invalid_fields=("entry", "stop", "target"),
                ),
            )

        risk = abs(entry - stop)
        reward = abs(target - entry)
        risk_reward = reward / risk if risk > 0.0 else 0.0
        parameters = model28_parameters()
        parameters.update(context_sync.audit())
        evidence_tier = str(selection.evidence_tier or "EXPLORATION_DEMO").upper()
        validated_tier = evidence_tier == "VALIDATED"
        certification_grade = (
            "REPLAY_VALIDATED_OOS" if validated_tier else "REPLAY_RANKED_EXPLORATION"
        )
        certification_status = (
            "M28_DEMO_VALIDATED" if validated_tier else "M28_DEMO_EXPLORATION"
        )
        parameters.update(
            {
                "setup_id": f"M28:{selection.occurrence_id}",
                "route_key": f"M28:{selection.occurrence_id}",
                "pattern_id": selection.pattern_id,
                "pattern_versioned_id": selection.versioned_id,
                "pattern_occurrence_id": selection.occurrence_id,
                "pattern_confidence": selection.confidence,
                "validation_performance": selection.validation_performance,
                "oos_performance": selection.oos_performance,
                "evidence_tier": evidence_tier,
                "adaptive_rank": selection.adaptive_rank,
                "pattern_family": selection.pattern_family,
                "selection_score": selection.selection_score,
                "repeat_position": selection.repeat_position,
                "repeat_limit": selection.repeat_limit,
                "repeat_probability": selection.repeat_probability,
                "repeat_basis": selection.repeat_basis,
                "entry_rule": selection.entry_rule,
                "stop_rule": selection.stop_rule,
                "target_rule": selection.target_rule,
                "expiration_rule": selection.expiration_rule,
                "max_holding_candles": selection.max_holding_candles,
                "cost_rule": selection.cost_rule,
                "stop_atr": selection.stop_atr,
                "target_atr": selection.target_atr,
                "geometry_method": selection.geometry_method,
                "pattern_reference_entry": reference_entry,
                "pattern_stop_distance": stop_distance,
                "pattern_target_distance": target_distance,
                "live_entry_reanchored": entry != reference_entry,
                "one_order_per_pattern_occurrence": True,
                "outcome_confirmations_before_entry": 0,
                "indicator_source": f"M28_SHARED_{pair}_M5_CLOSED_CANDLES",
                "indicator_generated_at": selection.selected_at,
                "indicator_closed_candle_time": selection.selected_at,
            }
        )
        diagnostics = (
            f"PADRAO={selection.pattern_id}",
            f"CONTRATO={selection.versioned_id}",
            f"OCORRENCIA={selection.occurrence_id}",
            f"CONFIANCA={selection.confidence:.6f}",
            f"VALIDACAO={selection.validation_performance:.6f}",
            f"OOS={selection.oos_performance:.6f}",
            f"TIER={evidence_tier}",
            f"RANK={selection.adaptive_rank}",
            f"FAMILIA={selection.pattern_family}",
            f"REPETICAO={selection.repeat_position}/{selection.repeat_limit}",
            f"PROB_REPETICAO={selection.repeat_probability:.6f}",
            f"REGRA_ENTRADA={selection.entry_rule}",
            f"REGRA_STOP={selection.stop_rule}",
            f"REGRA_ALVO={selection.target_rule}",
            f"EXPIRACAO={selection.expiration_rule}",
            f"HOLD_MAX={selection.max_holding_candles}_M5",
            f"CUSTO={selection.cost_rule}",
            f"SL_ATR={selection.stop_atr:.6f}",
            f"TP_ATR={selection.target_atr:.6f}",
            f"M28={MODEL_28_CONTRACT_VERSION}",
        )
        plan = MT5ResearchTradePlan(
            symbol=pair,
            timeframe=MODEL_28_TIMEFRAME,
            direction=direction,
            entry_price=entry,
            stop=stop,
            target=target,
            risk_reward=risk_reward,
            stop_multiplier=1.0,
            exit_model=MODEL_28_BETA_ID,
            exit_score=selection.confidence,
            exit_candidates=1,
            status="PLANO_VALIDO",
            risk_pips=risk,
            reward_pips=reward,
            risk_percent=abs(risk / entry) if entry else 0.0,
            reward_percent=abs(reward / entry) if entry else 0.0,
            stop_reason=(
                "SL empirico especifico deste Pattern ID, aprendido na amostra "
                "Discovery e congelado antes da validacao."
            ),
            target_reason=(
                "TP empirico especifico deste Pattern ID, aprendido na amostra "
                "Discovery e congelado antes da validacao."
            ),
            stop_management=MODEL_28_STOP_MANAGEMENT,
            stop_management_parameters=parameters,
            stop_management_reason=(
                "M28 preserva SL/TP e prazo maximo do contrato empirico reconhecido "
                "ao vivo."
            ),
            alpha_id=MODEL_28_ALPHA_ID,
            alpha_version=selection.versioned_id,
            beta_id=MODEL_28_BETA_ID,
            beta_version=MODEL_28_CONTRACT_VERSION,
            beta_mode="EMPIRICAL_PATTERN_CONTRACT",
            beta_reason=(
                "Saida por SL, TP ou expiracao aprendidos para o Pattern ID nas "
                "100 mil velas."
            ),
            source=MODEL_28_SOURCE,
            reason=selection.reason,
            diagnostics=diagnostics,
            certification_score=max(0.0, selection.confidence * 100.0),
            certification_grade=certification_grade,
            certification_status=certification_status,
            certification_usage="Modelo M28 autorizado somente para MT5 Demo.",
            certification_demo_allowed=True,
        )
        return (
            replace(
                row,
                pair=pair,
                timeframe=MODEL_28_TIMEFRAME,
                lab_timeframe=MODEL_28_TIMEFRAME,
                last_candle_time=selection.selected_at,
                decision=direction,
                theoretical_entry_direction=direction,
                theoretical_entry_status="SINAL_TEORICO",
                theoretical_entry_candle=selection.selected_at,
                theoretical_entry_price=entry,
                theoretical_entry_reason=selection.reason,
                active_model=f"M28_ADAPTIVE_{selection.pattern_id}",
                active_model_indicators=diagnostics,
                active_model_score=selection.confidence,
                reason=selection.reason,
                lab_alpha_id=MODEL_28_ALPHA_ID,
                lab_alpha_version=selection.versioned_id,
                beta_id=MODEL_28_BETA_ID,
                beta_version=MODEL_28_CONTRACT_VERSION,
                beta_mode="EMPIRICAL_PATTERN_CONTRACT",
                lab_parameters=parameters,
                lab_configuration_source=MODEL_28_SOURCE,
                lab_confidence=selection.confidence,
                lab_ict_score=max(0.0, selection.confidence * 100.0),
                lab_ict_grade=certification_grade,
                lab_ict_status=certification_status,
                lab_ict_usage=plan.certification_usage,
                lab_ict_demo_allowed=True,
                entry_filter_status="OK",
                entry_filter_parameter=selection.pattern_id,
                entry_filter_reading=selection.versioned_id,
                entry_filter_reason=selection.reason,
                research_plan_status="PLANO_VALIDO",
                research_plan_source=MODEL_28_SOURCE,
                research_plan_entry_price=entry,
                research_plan_stop=stop,
                research_plan_target=target,
                research_plan_risk_reward=risk_reward,
                research_plan_risk_pips=risk,
                research_plan_reward_pips=reward,
                research_plan_stop_management=MODEL_28_STOP_MANAGEMENT,
                research_plan_stop_management_parameters=parameters,
                research_plan_reason=selection.reason,
                research_plan_diagnostics=diagnostics,
            ),
            plan,
        )

    @observe_plans("SOURCE", executor="M26")
    def _mt5_model26_smart_money_plans(
        self,
        row: DashboardMT5ForexSignalRowViewModel,
        fallback_plan: MT5ResearchTradePlan,
    ) -> tuple[
        tuple[DashboardMT5ForexSignalRowViewModel, MT5ResearchTradePlan], ...
    ]:
        """Materializa simultaneamente cada rota M26 pronta no mesmo ciclo."""
        if str(row.pair or "").upper() != MODEL_26_SYMBOL:
            return ()
        return tuple(
            self._mt5_model26_smart_money_plan(
                row,
                fallback_plan,
                decision=decision,
            )
            for decision in self._get_model26_entry_decisions()
            if decision.ready
        )

    def _mt5_model26_smart_money_plan(
        self,
        row: DashboardMT5ForexSignalRowViewModel,
        fallback_plan: MT5ResearchTradePlan,
        *,
        decision: Model26Decision | None = None,
    ) -> tuple[DashboardMT5ForexSignalRowViewModel, MT5ResearchTradePlan]:
        """Materializa o M26 por continuidade ou lateralizacao de candles."""
        pair = str(row.pair or "").upper()
        if pair != MODEL_26_SYMBOL:
            reason = f"M26 opera exclusivamente {MODEL_26_SYMBOL}/{MODEL_26_TIMEFRAME}."
            return (
                replace(
                    row,
                    timeframe=MODEL_26_TIMEFRAME,
                    decision="WAIT",
                    theoretical_entry_direction="WAIT",
                    theoretical_entry_status="PAIR_OUTSIDE_MODEL_SCOPE",
                    theoretical_entry_price=None,
                    theoretical_entry_reason=reason,
                    research_plan_status="PAIR_OUTSIDE_MODEL_SCOPE",
                    research_plan_reason=reason,
                ),
                replace(
                    fallback_plan,
                    symbol=pair,
                    timeframe=MODEL_26_TIMEFRAME,
                    direction="WAIT",
                    entry_price=None,
                    stop=None,
                    target=None,
                    status="PAIR_OUTSIDE_MODEL_SCOPE",
                    reason=reason,
                    invalid_reason="PAIR_OUTSIDE_MODEL_SCOPE",
                    invalid_fields=("symbol",),
                ),
            )
        decision = decision or self._get_model26_entry_decision()
        parameters = model26_parameters()
        parameters.update(
            {
                "active_entry_order_type": decision.entry_order_type,
                "active_signal_kind": decision.signal_kind,
                "route_key": decision.route_key,
                "indicator_source": OPERATIONAL_INDICATOR_SOURCE,
                "indicator_generated_at": decision.current_candle_time,
                "indicator_closed_candle_time": decision.closed_candle_time,
                "setup_id": decision.setup_id,
                "pullback_candles": decision.pullback_candles,
                "trend_candles_before_pullback": (
                    decision.trend_candles_before_pullback
                ),
                "last_swing_price": decision.last_swing_price,
                "last_swing_time": decision.last_swing_time,
                "range_low": decision.range_low,
                "range_high": decision.range_high,
                "structure_sequence": decision.structure_sequence,
                "rsi14": decision.rsi14,
                "exhaustion_armed_at": decision.exhaustion_armed_at,
                "execution_volume": (
                    parameters.get("lateralization_volume")
                    if decision.signal_kind == "LATERALIZATION"
                    else parameters.get("continuation_volume")
                ),
            }
        )
        diagnostics = (
            f"ROTA={decision.signal_kind}",
            f"SINAL={decision.signal_kind}",
            f"ORDEM={decision.entry_order_type}",
            f"SEQUENCIA={decision.structure_sequence}",
            f"RSI14={decision.rsi14 if decision.rsi14 is not None else 'N/D'}",
            f"EXHAUSTAO_ARMADA_EM={decision.exhaustion_armed_at}",
            f"RANGE_LOW={decision.range_low or 'N/D'}",
            f"RANGE_HIGH={decision.range_high or 'N/D'}",
            f"MARCA_SL={decision.last_swing_price or 'N/D'}",
            f"CONTRATO={MODEL_26_CONTRACT_VERSION}/{MODEL_26_CONTRACT_FINGERPRINT}",
        )
        common = dict(
            symbol=MODEL_26_SYMBOL,
            timeframe=MODEL_26_TIMEFRAME,
            source=MODEL_26_SOURCE,
            stop_management=MODEL_26_STOP_MANAGEMENT,
            stop_management_parameters=parameters,
            alpha_id=MODEL_26_ALPHA_ID,
            alpha_version=MODEL_26_ALPHA_VERSION,
            beta_id=MODEL_26_BETA_ID,
            beta_version=MODEL_26_BETA_VERSION,
            beta_mode="CANDLE_ROUTE_TP_OR_FULL_EXIT",
            diagnostics=diagnostics,
        )
        if not decision.ready:
            wait_plan = replace(
                fallback_plan,
                direction="WAIT",
                entry_price=None,
                stop=None,
                target=None,
                risk_reward=0.0,
                status=decision.status,
                reason=decision.reason,
                invalid_reason=decision.status,
                invalid_fields=("entry_trigger",),
                **common,
            )
            return (
                replace(
                    row,
                    pair=MODEL_26_SYMBOL,
                    timeframe=MODEL_26_TIMEFRAME,
                    lab_timeframe=MODEL_26_TIMEFRAME,
                    last_candle_time=decision.current_candle_time,
                    decision="WAIT",
                    theoretical_entry_direction="WAIT",
                    theoretical_entry_status=decision.status,
                    theoretical_entry_candle=decision.closed_candle_time,
                    theoretical_entry_price=None,
                    theoretical_entry_reason=decision.reason,
                    active_model="M26_CANDLE_CONTINUATION_OR_RANGE",
                    active_model_indicators=diagnostics,
                    reason=decision.reason,
                    lab_alpha_id=MODEL_26_ALPHA_ID,
                    lab_alpha_version=MODEL_26_ALPHA_VERSION,
                    beta_id=MODEL_26_BETA_ID,
                    beta_version=MODEL_26_BETA_VERSION,
                    beta_mode="CANDLE_ROUTE_TP_OR_FULL_EXIT",
                    lab_parameters=parameters,
                    lab_configuration_source=MODEL_26_SOURCE,
                    research_plan_status=decision.status,
                    research_plan_source=MODEL_26_SOURCE,
                    research_plan_reason=decision.reason,
                    research_plan_diagnostics=diagnostics,
                ),
                wait_plan,
            )
        entry = float(decision.entry_price or 0.0)
        stop = float(decision.initial_stop or 0.0)
        target = float(decision.target or 0.0)
        risk = abs(entry - stop)
        reward = abs(target - entry)
        risk_reward = reward / risk if target and risk > 0.0 else 0.0
        lateralization_route = decision.signal_kind == "LATERALIZATION"
        exhaustion_route = decision.signal_kind == "EXHAUSTION"
        plan = MT5ResearchTradePlan(
            direction=decision.direction,
            entry_price=entry,
            stop=stop,
            target=target,
            risk_reward=risk_reward,
            stop_multiplier=0.0,
            exit_model=MODEL_26_BETA_VERSION,
            exit_score=100.0,
            exit_candidates=1,
            status="PLANO_VALIDO",
            risk_pips=risk,
            reward_pips=reward,
            risk_percent=abs(risk / entry) if entry else 0.0,
            reward_percent=abs(reward / entry) if entry and target else 0.0,
            stop_reason=(
                "SL 0,01 alem da borda de entrada do range."
                if lateralization_route
                else "SL 0,01 alem do candle de recuo da continuidade."
            ),
            target_reason=(
                "Lateralizacao: TP na borda oposta marcada pelo padrao 2+2."
                if lateralization_route
                else "Exaustao sem TP fixo; saida pelo retorno do RSI em 30/70."
                if exhaustion_route
                else "Continuidade sem TP fixo; saida por Full Exit M26."
            ),
            stop_management_reason=(
                "Continuidade move SL por recuos confirmados e faz Full Exit por dois candles opostos; range preserva SL/TP."
            ),
            beta_reason=(
                "Saida por SL ou Full Exit confirmado no candle M5 fechado."
            ),
            reason=decision.reason,
            rr_current=0.0,
            rr_minimum=0.0,
            certification_score=100.0,
            certification_grade="USER_DEFINED_DEMO",
            certification_status="USER_APPROVED_DEMO_RULE",
            certification_usage="Modelo M26 autorizado somente para MT5 Demo.",
            certification_demo_allowed=True,
            **common,
        )
        return (
            replace(
                row,
                pair=MODEL_26_SYMBOL,
                timeframe=MODEL_26_TIMEFRAME,
                lab_timeframe=MODEL_26_TIMEFRAME,
                last_candle_time=decision.current_candle_time,
                decision=decision.direction,
                theoretical_entry_direction=decision.direction,
                theoretical_entry_status=(
                    "SINAL_TEORICO"
                    if decision.entry_order_type == "MARKET"
                    else "ORDEM_PENDENTE_TEORICA"
                ),
                theoretical_entry_candle=decision.closed_candle_time,
                theoretical_entry_price=entry,
                theoretical_entry_reason=decision.reason,
                active_model="M26_CANDLE_CONTINUATION_OR_RANGE",
                active_model_indicators=diagnostics,
                reason=decision.reason,
                lab_alpha_id=MODEL_26_ALPHA_ID,
                lab_alpha_version=MODEL_26_ALPHA_VERSION,
                beta_id=MODEL_26_BETA_ID,
                beta_version=MODEL_26_BETA_VERSION,
                beta_mode="CANDLE_ROUTE_TP_OR_FULL_EXIT",
                lab_parameters=parameters,
                lab_configuration_source=MODEL_26_SOURCE,
                lab_confidence=1.0,
                lab_ict_score=100.0,
                lab_ict_grade="USER_DEFINED_DEMO",
                lab_ict_status="USER_APPROVED_DEMO_RULE",
                lab_ict_usage=plan.certification_usage,
                lab_ict_demo_allowed=True,
                entry_filter_status="OK",
                entry_filter_parameter="M26_CANDLE_CONTINUATION_OR_RANGE",
                entry_filter_reading=decision.status,
                entry_filter_reason=decision.reason,
                research_plan_status="PLANO_VALIDO",
                research_plan_source=MODEL_26_SOURCE,
                research_plan_entry_price=entry,
                research_plan_stop=stop,
                research_plan_target=target,
                research_plan_risk_reward=risk_reward,
                research_plan_risk_pips=risk,
                research_plan_reward_pips=reward,
                research_plan_stop_management=MODEL_26_STOP_MANAGEMENT,
                research_plan_stop_management_parameters=parameters,
                research_plan_reason=decision.reason,
                research_plan_diagnostics=diagnostics,
            ),
            plan,
        )

    @observe_plans("SOURCE", executor="M27")
    def _mt5_model27_mirror_plans(
        self,
        row: DashboardMT5ForexSignalRowViewModel,
        fallback_plan: MT5ResearchTradePlan,
    ) -> tuple[
        tuple[DashboardMT5ForexSignalRowViewModel, MT5ResearchTradePlan], ...
    ]:
        """Espelha cada rota pronta do M26 sem recalcular seus gatilhos."""
        source_plans = self._mt5_model26_smart_money_plans(row, fallback_plan)
        return tuple(
            self._mt5_model27_mirror_from_source(source_row, source_plan)
            for source_row, source_plan in source_plans
        )

    def _mt5_model27_mirror_from_source(
        self,
        source_row: DashboardMT5ForexSignalRowViewModel,
        source_plan: MT5ResearchTradePlan,
    ) -> tuple[DashboardMT5ForexSignalRowViewModel, MT5ResearchTradePlan]:
        geometry = mirror_model26_geometry(
            source_plan.direction,
            source_plan.entry_price,
            source_plan.stop,
        )
        source_parameters = dict(source_plan.stop_management_parameters or {})
        source_order_type = str(
            source_parameters.get("active_entry_order_type") or "MARKET"
        ).upper()
        mirrored_order_type = mirror_model26_order_type(source_order_type)
        signal_kind = str(
            source_parameters.get("active_signal_kind") or "CONTINUATION"
        ).upper()
        parameters = model27_parameters()
        parameters.update(source_parameters)
        parameters.update(
            {
                "source_operational_model": MT5_OPERATIONAL_MODEL_26,
                "source_alpha_id": source_plan.alpha_id,
                "source_beta_id": source_plan.beta_id,
                "source_direction": source_plan.direction,
                "source_stop": float(source_plan.stop or 0.0),
                "source_order_type": source_order_type,
                "active_entry_order_type": mirrored_order_type,
                "active_signal_kind": signal_kind,
                "route_key": f"M27_{signal_kind}",
                "setup_id": f"M27_MIRROR_{signal_kind}",
                "execution_volume": MODEL_27_VOLUME,
                "mirror_contract": MODEL_27_CONTRACT_VERSION,
            }
        )
        diagnostics = (
            f"M27_ESPELHO_DE=M26/{signal_kind}",
            f"DIRECAO_FONTE={source_plan.direction}",
            f"ORDEM_FONTE={source_order_type}",
            f"ORDEM_M27={mirrored_order_type}",
            f"TP_M27=SL_M26={geometry.target}",
            "RR_M27=1.0",
            f"LOTE_M27={MODEL_27_VOLUME:.2f}",
        )
        mirrored_plan = replace(
            source_plan,
            symbol=MODEL_27_SYMBOL,
            timeframe=MODEL_27_TIMEFRAME,
            direction=geometry.direction,
            entry_price=geometry.entry_price,
            stop=geometry.stop,
            target=geometry.target,
            risk_reward=1.0,
            risk_pips=abs(geometry.entry_price - geometry.stop),
            reward_pips=abs(geometry.target - geometry.entry_price),
            risk_percent=abs((geometry.entry_price - geometry.stop) / geometry.entry_price),
            reward_percent=abs((geometry.target - geometry.entry_price) / geometry.entry_price),
            source=MODEL_27_SOURCE,
            stop_management=MODEL_27_STOP_MANAGEMENT,
            stop_management_parameters=parameters,
            alpha_id=MODEL_27_ALPHA_ID,
            alpha_version=MODEL_27_ALPHA_VERSION,
            beta_id=MODEL_27_BETA_ID,
            beta_version=MODEL_27_BETA_VERSION,
            beta_mode="FIXED_RR1_M26_MIRROR",
            exit_model=MODEL_27_BETA_VERSION,
            stop_reason="SL M27 simetrico ao TP espelhado, preservando RR 1:1.",
            target_reason="TP M27 exatamente no SL original do M26.",
            stop_management_reason="SL/TP fixos e independentes; sem gestao do M26.",
            beta_reason="Saida fixa por SL ou TP do espelho RR 1:1.",
            reason=f"M27 espelhou a rota {signal_kind} pronta do M26.",
            diagnostics=diagnostics,
        )
        mirrored_row = replace(
            source_row,
            pair=MODEL_27_SYMBOL,
            timeframe=MODEL_27_TIMEFRAME,
            lab_timeframe=MODEL_27_TIMEFRAME,
            decision=geometry.direction,
            theoretical_entry_direction=geometry.direction,
            theoretical_entry_price=geometry.entry_price,
            theoretical_entry_reason=mirrored_plan.reason,
            active_model=f"M27_MIRROR_M26_{signal_kind}",
            active_model_indicators=diagnostics,
            reason=mirrored_plan.reason,
            lab_alpha_id=MODEL_27_ALPHA_ID,
            lab_alpha_version=MODEL_27_ALPHA_VERSION,
            beta_id=MODEL_27_BETA_ID,
            beta_version=MODEL_27_BETA_VERSION,
            beta_mode="FIXED_RR1_M26_MIRROR",
            lab_parameters=parameters,
            lab_configuration_source=MODEL_27_SOURCE,
            research_plan_source=MODEL_27_SOURCE,
            research_plan_entry_price=geometry.entry_price,
            research_plan_stop=geometry.stop,
            research_plan_target=geometry.target,
            research_plan_risk_reward=1.0,
            research_plan_risk_pips=abs(geometry.entry_price - geometry.stop),
            research_plan_reward_pips=abs(geometry.target - geometry.entry_price),
            research_plan_stop_management=MODEL_27_STOP_MANAGEMENT,
            research_plan_stop_management_parameters=parameters,
            research_plan_reason=mirrored_plan.reason,
            research_plan_diagnostics=diagnostics,
        )
        return mirrored_row, mirrored_plan

    def _mt5_model8_xau_m5_plan(
        self,
        row: DashboardMT5ForexSignalRowViewModel,
        fallback_plan: MT5ResearchTradePlan,
    ) -> tuple[DashboardMT5ForexSignalRowViewModel, MT5ResearchTradePlan]:
        """Materializa entrada inicial a mercado e reentrada Stop do M8."""
        pair = str(row.pair or "").upper()
        if pair != MODEL_8_SYMBOL:
            reason = f"M8 opera exclusivamente {MODEL_8_SYMBOL}."
            return (
                replace(
                    row,
                    decision="WAIT",
                    timeframe=MODEL_8_TIMEFRAME,
                    theoretical_entry_direction="WAIT",
                    theoretical_entry_status="PAIR_OUTSIDE_MODEL_SCOPE",
                    theoretical_entry_price=None,
                    theoretical_entry_reason=reason,
                    research_plan_status="PAIR_OUTSIDE_MODEL_SCOPE",
                    research_plan_reason=reason,
                ),
                replace(
                    fallback_plan,
                    status="PAIR_OUTSIDE_MODEL_SCOPE",
                    entry_price=None,
                    stop=None,
                    target=None,
                    reason=reason,
                    invalid_reason="PAIR_OUTSIDE_MODEL_SCOPE",
                    invalid_fields=("symbol",),
                ),
            )

        decision = self.get_model8_entry_decision()
        parameters = model8_parameters()
        parameters["active_entry_order_type"] = decision.entry_order_type
        parameters.update(
            {
                "indicator_source": OPERATIONAL_INDICATOR_SOURCE,
                "indicator_generated_at": decision.current_candle_time,
                "indicator_closed_candle_time": decision.closed_candle_time,
                "structural_target_price": decision.structural_target_price,
                "structural_target_time": decision.structural_target_time,
            }
        )
        diagnostics = (
            f"SMA20={decision.sma20 if decision.sma20 is not None else 'N/D'}",
            f"SMA50={decision.sma50 if decision.sma50 is not None else 'N/D'}",
            f"RSI14={decision.rsi14 if decision.rsi14 is not None else 'N/D'}",
            f"SIGNAL_KIND={decision.signal_kind}",
            f"LAST_SWING={decision.last_swing_price or 'N/D'}",
            f"STRUCTURAL_TARGET={decision.structural_target_price or 'N/D'}",
            f"ENTRY={decision.entry_order_type}",
            "TAKE_PROFIT=DISABLED",
        )
        common_plan = dict(
            symbol=MODEL_8_SYMBOL,
            timeframe=MODEL_8_TIMEFRAME,
            target=None,
            risk_reward=0.0,
            source="MODEL_8_MANUAL_RULE",
            stop_management=MODEL_8_STOP_MANAGEMENT,
            stop_management_parameters=parameters,
            alpha_id=MODEL_8_ALPHA_ID,
            alpha_version=MODEL_8_ALPHA_VERSION,
            beta_id=MODEL_8_BETA_ID,
            beta_version=MODEL_8_BETA_VERSION,
            beta_mode="FULL_EXIT_RSI70_30_CROSS_OR_SMA_INVERSION",
            diagnostics=diagnostics,
        )
        if not decision.ready:
            wait_plan = replace(
                fallback_plan,
                direction="WAIT",
                entry_price=None,
                stop=None,
                status=decision.status,
                reason=decision.reason,
                invalid_reason=decision.status,
                invalid_fields=("entry_trigger",),
                **common_plan,
            )
            return (
                replace(
                    row,
                    timeframe=MODEL_8_TIMEFRAME,
                    lab_timeframe=MODEL_8_TIMEFRAME,
                    last_candle_time=decision.current_candle_time,
                    decision="WAIT",
                    theoretical_entry_direction="WAIT",
                    theoretical_entry_status=decision.status,
                    theoretical_entry_candle=decision.closed_candle_time,
                    theoretical_entry_price=None,
                    theoretical_entry_reason=decision.reason,
                    active_model="M8_XAU_M5_SMA20_50_RSI14",
                    active_model_indicators=diagnostics,
                    reason=decision.reason,
                    short_average=decision.sma20,
                    long_average=decision.sma50,
                    lab_alpha_id=MODEL_8_ALPHA_ID,
                    lab_alpha_version=MODEL_8_ALPHA_VERSION,
                    beta_id=MODEL_8_BETA_ID,
                    beta_version=MODEL_8_BETA_VERSION,
                    beta_mode="FULL_EXIT_RSI70_30_CROSS_OR_SMA_INVERSION",
                    lab_parameters=parameters,
                    lab_configuration_source="MODEL_8_MANUAL_RULE",
                    research_plan_status=decision.status,
                    research_plan_source="MODEL_8_MANUAL_RULE",
                    research_plan_reason=decision.reason,
                    research_plan_diagnostics=diagnostics,
                ),
                wait_plan,
            )

        entry = float(decision.entry_price or 0.0)
        stop = float(decision.initial_stop or 0.0)
        risk = abs(entry - stop)
        plan = MT5ResearchTradePlan(
            direction=decision.direction,
            entry_price=entry,
            stop=stop,
            target=0.0,
            risk_reward=0.0,
            stop_multiplier=0.0,
            exit_model=MODEL_8_BETA_VERSION,
            exit_score=0.0,
            exit_candidates=2,
            status="PLANO_VALIDO",
            risk_pips=risk,
            reward_pips=0.0,
            risk_percent=abs(risk / entry) if entry else 0.0,
            reward_percent=0.0,
            stop_reason="1 pip alem do ultimo fundo/topo M5 confirmado (pivo 2+2).",
            target_reason="M8 nao usa TP fixo.",
            stop_management_reason="Full exit no cruzamento confirmado RSI 70/30 ou inversao SMA20/SMA50.",
            beta_reason="Full exit no cruzamento confirmado RSI 70/30 ou inversao SMA20/SMA50.",
            source="MODEL_8_MANUAL_RULE",
            reason=decision.reason,
            rr_current=0.0,
            rr_minimum=0.0,
            certification_score=100.0,
            certification_grade="USER_DEFINED_DEMO",
            certification_status="USER_APPROVED_DEMO_RULE",
            certification_usage="Regra manual autorizada exclusivamente para MT5 Demo.",
            certification_demo_allowed=True,
            **{key: value for key, value in common_plan.items() if key not in {"target", "risk_reward", "source"}},
        )
        return (
            replace(
                row,
                timeframe=MODEL_8_TIMEFRAME,
                lab_timeframe=MODEL_8_TIMEFRAME,
                last_candle_time=decision.current_candle_time,
                decision=decision.direction,
                theoretical_entry_direction=decision.direction,
                theoretical_entry_status=(
                    "ORDEM_STOP_TEORICA"
                    if decision.signal_kind == "REENTRY"
                    else "SINAL_TEORICO"
                ),
                theoretical_entry_candle=decision.closed_candle_time,
                theoretical_entry_price=entry,
                theoretical_entry_reason=decision.reason,
                active_model="M8_XAU_M5_SMA20_50_RSI14",
                active_model_indicators=diagnostics,
                active_model_score=1.0,
                reason=decision.reason,
                short_average=decision.sma20,
                long_average=decision.sma50,
                swing_low=decision.last_swing_price if decision.direction == "BUY" else row.swing_low,
                swing_high=decision.last_swing_price if decision.direction == "SELL" else row.swing_high,
                lab_alpha_id=MODEL_8_ALPHA_ID,
                lab_alpha_version=MODEL_8_ALPHA_VERSION,
                beta_id=MODEL_8_BETA_ID,
                beta_version=MODEL_8_BETA_VERSION,
                beta_mode="FULL_EXIT_RSI70_30_CROSS_OR_SMA_INVERSION",
                beta_reason=plan.beta_reason,
                lab_parameters=parameters,
                lab_configuration_source="MODEL_8_MANUAL_RULE",
                lab_confidence=1.0,
                lab_ict_score=100.0,
                lab_ict_grade="USER_DEFINED_DEMO",
                lab_ict_status="USER_APPROVED_DEMO_RULE",
                lab_ict_usage=plan.certification_usage,
                lab_ict_demo_allowed=True,
                entry_filter_status="OK",
                entry_filter_parameter="M8_RSI50_WITH_SMA_DIRECTION",
                entry_filter_reading=decision.status,
                entry_filter_reason=decision.reason,
                research_plan_status="PLANO_VALIDO",
                research_plan_source="MODEL_8_MANUAL_RULE",
                research_plan_entry_price=entry,
                research_plan_stop=stop,
                research_plan_target=0.0,
                research_plan_risk_reward=0.0,
                research_plan_risk_pips=risk,
                research_plan_stop_management=MODEL_8_STOP_MANAGEMENT,
                research_plan_stop_management_parameters=parameters,
                research_plan_reason=decision.reason,
                research_plan_diagnostics=diagnostics,
            ),
            plan,
        )

    def _mt5_xau_trend_filter_plan(
        self,
        row: DashboardMT5ForexSignalRowViewModel,
        fallback_plan: MT5ResearchTradePlan,
        model_id: str,
    ) -> tuple[DashboardMT5ForexSignalRowViewModel, MT5ResearchTradePlan]:
        """Materializa B-E sem duplicar o contrato estrutural do setup A."""
        spec = trend_filter_spec(model_id)
        if spec is None:
            return row, fallback_plan
        base_row, base_plan = self._mt5_model8_xau_m5_plan(row, fallback_plan)
        if str(row.pair or "").upper() != MODEL_8_SYMBOL:
            reason = f"M{spec.number} opera exclusivamente {MODEL_8_SYMBOL}."
            return (
                replace(
                    base_row,
                    decision="WAIT",
                    theoretical_entry_direction="WAIT",
                    theoretical_entry_status="PAIR_OUTSIDE_MODEL_SCOPE",
                    theoretical_entry_price=None,
                    theoretical_entry_reason=reason,
                    research_plan_status="PLANO_INVALIDO",
                    research_plan_entry_price=None,
                    research_plan_stop=None,
                    research_plan_target=None,
                    research_plan_reason=reason,
                ),
                replace(
                    base_plan,
                    direction="WAIT",
                    entry_price=None,
                    stop=None,
                    target=None,
                    status="PLANO_INVALIDO",
                    reason=reason,
                    invalid_reason="PAIR_OUTSIDE_MODEL_SCOPE",
                    invalid_fields=("symbol",),
                ),
            )
        decision = self.get_xau_trend_filter_entry_decision(model_id)
        parameters = xau_trend_filter_parameters(model_id)
        parameters["active_entry_order_type"] = decision.base.entry_order_type
        parameters.update(
            {
                "indicator_source": OPERATIONAL_INDICATOR_SOURCE,
                "indicator_generated_at": decision.base.current_candle_time,
                "indicator_closed_candle_time": decision.base.closed_candle_time,
                "structural_target_price": decision.base.structural_target_price,
                "structural_target_time": decision.base.structural_target_time,
            }
        )
        diagnostics = tuple(base_row.active_model_indicators) + (
            f"SETUP={spec.setup}",
            f"ENTRY={decision.base.entry_order_type}",
            f"ADX14={decision.adx14 if decision.adx14 is not None else 'N/D'}",
            f"ATR14={decision.atr14 if decision.atr14 is not None else 'N/D'}",
            f"DISTANCE_ATR={decision.distance_atr if decision.distance_atr is not None else 'N/D'}",
            f"SMA50_SLOPE_ATR={decision.sma50_slope_atr if decision.sma50_slope_atr is not None else 'N/D'}",
            f"PASSED={','.join(decision.passed_filters) or 'NONE'}",
            f"FAILED={','.join(decision.failed_filters) or 'NONE'}",
        )
        identity = {
            "alpha_id": spec.alpha_id,
            "alpha_version": spec.alpha_version,
            "beta_id": spec.beta_id,
            "beta_version": spec.beta_version,
            "beta_mode": "FULL_EXIT_RSI70_30_CROSS_OR_SMA_INVERSION",
            "source": spec.source,
            "stop_management": spec.stop_management,
            "stop_management_parameters": parameters,
            "diagnostics": diagnostics,
        }
        if not decision.ready:
            plan = replace(
                base_plan,
                direction="WAIT",
                entry_price=None,
                stop=None,
                target=None,
                status=decision.status,
                reason=decision.reason,
                invalid_reason=decision.status,
                invalid_fields=("entry_trigger", "sideways_filter"),
                **identity,
            )
            return (
                replace(
                    base_row,
                    decision="WAIT",
                    theoretical_entry_direction="WAIT",
                    theoretical_entry_status=decision.status,
                    theoretical_entry_price=None,
                    theoretical_entry_reason=decision.reason,
                    active_model=f"M{spec.number}_SETUP_{spec.setup}_XAU_M5",
                    active_model_indicators=diagnostics,
                    reason=decision.reason,
                    lab_alpha_id=spec.alpha_id,
                    lab_alpha_version=spec.alpha_version,
                    beta_id=spec.beta_id,
                    beta_version=spec.beta_version,
                    lab_parameters=parameters,
                    lab_configuration_source=spec.source,
                    entry_filter_status=(
                        "BLOQUEADO" if decision.failed_filters else "AGUARDANDO"
                    ),
                    entry_filter_parameter=f"SETUP_{spec.setup}_SIDEWAYS_FILTER",
                    entry_filter_reading=decision.status,
                    entry_filter_reason=decision.reason,
                    research_plan_status=decision.status,
                    research_plan_source=spec.source,
                    research_plan_entry_price=None,
                    research_plan_stop=None,
                    research_plan_target=None,
                    research_plan_reason=decision.reason,
                    research_plan_diagnostics=diagnostics,
                ),
                plan,
            )
        entry = float(decision.base.entry_price or 0.0)
        stop = float(decision.base.initial_stop or 0.0)
        risk = abs(entry - stop)
        target = xau_reentry_target(
            model_id,
            decision.base.direction,
            entry,
            decision.base.entry_order_type,
            decision.base.structural_target_price,
        )
        reward = abs(target - entry) if target else 0.0
        risk_reward = reward / risk if risk > 0.0 and reward > 0.0 else 0.0
        plan = replace(
            base_plan,
            direction=decision.base.direction,
            entry_price=entry,
            stop=stop,
            target=target,
            risk_reward=risk_reward,
            risk_pips=risk,
            reward_pips=reward,
            risk_percent=abs(risk / entry) if entry else 0.0,
            reward_percent=abs(reward / entry) if entry else 0.0,
            target_reason=(
                "Reentrada com TP no topo/fundo M5 confirmado antes da correcao; "
                "Full Exit por perda do RSI50 ou inversao SMA permanece ativo."
                if target
                else "Entrada inicial sem TP; Full Exit do modelo permanece ativo."
            ),
            status="PLANO_VALIDO",
            reason=decision.reason,
            invalid_reason="",
            invalid_fields=(),
            **identity,
        )
        return (
            replace(
                base_row,
                decision=decision.base.direction,
                theoretical_entry_direction=decision.base.direction,
                theoretical_entry_status=(
                    "ORDEM_STOP_TEORICA"
                    if decision.base.signal_kind == "REENTRY"
                    else "SINAL_TEORICO"
                ),
                theoretical_entry_price=entry,
                active_model=f"M{spec.number}_SETUP_{spec.setup}_XAU_M5",
                active_model_indicators=diagnostics,
                reason=decision.reason,
                theoretical_entry_reason=decision.reason,
                lab_alpha_id=spec.alpha_id,
                lab_alpha_version=spec.alpha_version,
                beta_id=spec.beta_id,
                beta_version=spec.beta_version,
                lab_parameters=parameters,
                lab_configuration_source=spec.source,
                entry_filter_status="OK",
                entry_filter_parameter=f"SETUP_{spec.setup}_SIDEWAYS_FILTER",
                entry_filter_reading=decision.status,
                entry_filter_reason=decision.reason,
                research_plan_source=spec.source,
                research_plan_entry_price=entry,
                research_plan_stop=stop,
                research_plan_target=target,
                research_plan_risk_reward=risk_reward,
                research_plan_risk_pips=risk,
                research_plan_stop_management=spec.stop_management,
                research_plan_stop_management_parameters=parameters,
                research_plan_reason=decision.reason,
                research_plan_diagnostics=diagnostics,
            ),
            plan,
        )

    def get_model15_entry_decision(
        self,
        *,
        read_only_fallback: bool = False,
    ) -> Model15EntryDecision:
        """Expoe M15; somente a UI pode reutilizar o ultimo estado auditado."""
        candles = getattr(self.mt5_market_data_service, "latest_forex_candles", {})
        rows = (
            list(candles.get((MODEL_15_SYMBOL, MODEL_15_TIMEFRAME), []) or [])
            if isinstance(candles, dict)
            else []
        )
        decision = evaluate_model15_entry(rows, pip_size=MODEL_15_PIP_SIZE)
        if read_only_fallback and len(rows) < 51:
            persisted = self._model15_decision_from_runtime_state()
            if persisted is not None:
                return persisted
            return decision
        self._persist_model15_runtime_state(decision)
        return decision

    def _model15_decision_from_runtime_state(
        self,
    ) -> Model15EntryDecision | None:
        payload = self.get_model15_runtime_state()
        status = str(payload.get("status") or "").strip()
        if not status or status == "M15_CANDLES_INSUFICIENTES":
            return None
        try:
            return Model15EntryDecision(
                direction=str(payload.get("direction") or "WAIT"),
                status=status,
                reason=str(payload.get("reason") or ""),
                current_candle_time=str(
                    payload.get("current_candle_time") or "N/D"
                ),
                previous_candle_time=str(
                    payload.get("previous_candle_time") or "N/D"
                ),
                entry_price=self._optional_float(payload.get("entry_price")),
                initial_stop=self._optional_float(payload.get("initial_stop")),
                ema20=self._optional_float(payload.get("ema20")),
                ema50=self._optional_float(payload.get("ema50")),
                previous_high=self._optional_float(payload.get("previous_high")),
                previous_low=self._optional_float(payload.get("previous_low")),
                current_high=self._optional_float(payload.get("current_high")),
                current_low=self._optional_float(payload.get("current_low")),
            )
        except (TypeError, ValueError):
            return None

    def get_model15_runtime_state(self) -> dict[str, Any]:
        """Return the latest compact M15 audit state persisted by the runtime."""

        try:
            payload = json.loads(
                _MODEL15_RUNTIME_STATE_PATH.read_text(encoding="utf-8")
            )
        except (OSError, json.JSONDecodeError):
            return {}
        return dict(payload) if isinstance(payload, dict) else {}

    def _persist_model15_runtime_state(self, decision: Model15EntryDecision) -> None:
        if os.getenv("PYTEST_CURRENT_TEST"):
            return
        payload = {
            **asdict(decision),
            "symbol": MODEL_15_SYMBOL,
            "timeframe": MODEL_15_TIMEFRAME,
            "operational_model": MT5_OPERATIONAL_MODEL_15,
            "captured_at": datetime.now(timezone.utc).isoformat(),
        }
        signature_payload = {
            key: value for key, value in payload.items() if key != "captured_at"
        }
        signature = json.dumps(
            signature_payload,
            ensure_ascii=True,
            sort_keys=True,
            default=str,
        )
        if signature == self.model15_runtime_state_signature:
            return
        if not self.model15_runtime_state_signature:
            previous = self.get_model15_runtime_state()
            previous.pop("captured_at", None)
            if previous == signature_payload:
                object.__setattr__(self, "model15_runtime_state_signature", signature)
                return
        target = _MODEL15_RUNTIME_STATE_PATH
        temporary = target.with_name(
            f"{target.name}.{os.getpid()}.{threading.get_ident()}.tmp"
        )
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            temporary.write_text(
                json.dumps(payload, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            temporary.replace(target)
        except OSError:
            try:
                temporary.unlink(missing_ok=True)
            except OSError:
                pass
            return
        object.__setattr__(self, "model15_runtime_state_signature", signature)

    def _mt5_model15_xau_m5_plan(
        self,
        row: DashboardMT5ForexSignalRowViewModel,
        fallback_plan: MT5ResearchTradePlan,
    ) -> tuple[DashboardMT5ForexSignalRowViewModel, MT5ResearchTradePlan]:
        """Materializa o breakout M5 do ouro sem TP fixo ou Lab pesado."""
        pair = str(row.pair or "").upper()
        if pair != MODEL_15_SYMBOL:
            reason = f"M15 opera exclusivamente {MODEL_15_SYMBOL}."
            return (
                replace(
                    row,
                    decision="WAIT",
                    timeframe=MODEL_15_TIMEFRAME,
                    theoretical_entry_direction="WAIT",
                    theoretical_entry_status="PAIR_OUTSIDE_MODEL_SCOPE",
                    theoretical_entry_price=None,
                    theoretical_entry_reason=reason,
                    research_plan_status="PAIR_OUTSIDE_MODEL_SCOPE",
                    research_plan_reason=reason,
                ),
                replace(
                    fallback_plan,
                    status="PAIR_OUTSIDE_MODEL_SCOPE",
                    entry_price=None,
                    stop=None,
                    target=None,
                    reason=reason,
                    invalid_reason="PAIR_OUTSIDE_MODEL_SCOPE",
                    invalid_fields=("symbol",),
                ),
            )

        decision = self.get_model15_entry_decision()
        parameters = model15_stop_management_parameters()
        diagnostics = (
            f"EMA20={decision.ema20 if decision.ema20 is not None else 'N/D'}",
            f"EMA50={decision.ema50 if decision.ema50 is not None else 'N/D'}",
            f"PREVIOUS_HIGH={decision.previous_high or 'N/D'}",
            f"PREVIOUS_LOW={decision.previous_low or 'N/D'}",
            f"CURRENT_HIGH={decision.current_high or 'N/D'}",
            f"CURRENT_LOW={decision.current_low or 'N/D'}",
            "ENTRY_BUFFER=1_PIP",
            "STOP_BUFFER=0_EXACT_EXTREME",
            "TAKE_PROFIT=DISABLED",
        )
        if not decision.ready:
            wait_plan = replace(
                fallback_plan,
                symbol=MODEL_15_SYMBOL,
                timeframe=MODEL_15_TIMEFRAME,
                direction="WAIT",
                entry_price=None,
                stop=None,
                target=None,
                risk_reward=0.0,
                status=decision.status,
                source="MODEL_15_MANUAL_RULE",
                reason=decision.reason,
                invalid_reason=decision.status,
                invalid_fields=("entry_trigger",),
                stop_management=MODEL_15_STOP_MANAGEMENT,
                stop_management_parameters=parameters,
                alpha_id=MODEL_15_ALPHA_ID,
                alpha_version=MODEL_15_ALPHA_VERSION,
                beta_id=MODEL_15_BETA_ID,
                beta_version=MODEL_15_BETA_VERSION,
                beta_mode="TRAILING_ONLY",
                diagnostics=diagnostics,
            )
            return (
                replace(
                    row,
                    timeframe=MODEL_15_TIMEFRAME,
                    lab_timeframe=MODEL_15_TIMEFRAME,
                    last_candle_time=decision.current_candle_time,
                    decision="WAIT",
                    theoretical_entry_direction="WAIT",
                    theoretical_entry_status=decision.status,
                    theoretical_entry_candle=decision.current_candle_time,
                    theoretical_entry_price=decision.entry_price,
                    theoretical_entry_reason=decision.reason,
                    active_model="M15_XAU_M5_EMA20_50_BREAKOUT",
                    active_model_indicators=diagnostics,
                    reason=decision.reason,
                    short_average=decision.ema20,
                    long_average=decision.ema50,
                    swing_high=decision.previous_high,
                    swing_low=decision.previous_low,
                    lab_alpha_id=MODEL_15_ALPHA_ID,
                    lab_alpha_version=MODEL_15_ALPHA_VERSION,
                    beta_id=MODEL_15_BETA_ID,
                    beta_version=MODEL_15_BETA_VERSION,
                    beta_mode="TRAILING_ONLY",
                    beta_reason="SL acompanha o extremo do candle M5 anterior.",
                    lab_parameters=parameters,
                    lab_configuration_source="MODEL_15_MANUAL_RULE",
                    entry_filter_status="AGUARDANDO",
                    entry_filter_parameter="M15_EMA_BREAKOUT_PREVIOUS_CANDLE",
                    entry_filter_reading=decision.status,
                    entry_filter_reason=decision.reason,
                    research_plan_status=decision.status,
                    research_plan_source="MODEL_15_MANUAL_RULE",
                    research_plan_entry_price=decision.entry_price,
                    research_plan_stop=decision.initial_stop,
                    research_plan_target=None,
                    research_plan_risk_reward=0.0,
                    research_plan_stop_management=MODEL_15_STOP_MANAGEMENT,
                    research_plan_stop_management_parameters=parameters,
                    research_plan_reason=decision.reason,
                    research_plan_diagnostics=diagnostics,
                ),
                wait_plan,
            )

        entry = float(decision.entry_price or 0.0)
        stop = float(decision.initial_stop or 0.0)
        risk = abs(entry - stop)
        reason = decision.reason
        plan = MT5ResearchTradePlan(
            symbol=MODEL_15_SYMBOL,
            timeframe=MODEL_15_TIMEFRAME,
            direction=decision.direction,
            entry_price=entry,
            stop=stop,
            target=0.0,
            risk_reward=0.0,
            stop_multiplier=0.0,
            exit_model=MODEL_15_BETA_VERSION,
            exit_score=0.0,
            exit_candidates=1,
            status="PLANO_VALIDO",
            risk_pips=risk,
            reward_pips=0.0,
            risk_percent=abs(risk / entry) if entry else 0.0,
            reward_percent=0.0,
            stop_reason="Extremo oposto exato do candle M5 anterior.",
            target_reason="M15 nao usa TP fixo; saida exclusivamente pelo SL movel.",
            stop_management=MODEL_15_STOP_MANAGEMENT,
            stop_management_parameters=parameters,
            stop_management_reason=(
                "A cada ciclo, usar o extremo do ultimo candle M5 fechado e "
                "mover o SL somente quando ficar mais protetivo."
            ),
            alpha_id=MODEL_15_ALPHA_ID,
            alpha_version=MODEL_15_ALPHA_VERSION,
            beta_id=MODEL_15_BETA_ID,
            beta_version=MODEL_15_BETA_VERSION,
            beta_mode="TRAILING_ONLY",
            beta_reason="Sem TP e sem Full Exit; encerramento pelo SL movel.",
            source="MODEL_15_MANUAL_RULE",
            reason=reason,
            rr_current=0.0,
            rr_minimum=0.0,
            diagnostics=diagnostics,
            certification_score=100.0,
            certification_grade="USER_DEFINED_DEMO",
            certification_status="USER_APPROVED_DEMO_RULE",
            certification_usage="Regra manual autorizada exclusivamente para MT5 Demo.",
            certification_demo_allowed=True,
        )
        return (
            replace(
                row,
                timeframe=MODEL_15_TIMEFRAME,
                lab_timeframe=MODEL_15_TIMEFRAME,
                last_candle_time=decision.current_candle_time,
                decision=decision.direction,
                theoretical_entry_direction=decision.direction,
                theoretical_entry_status="SINAL_TEORICO",
                theoretical_entry_candle=decision.current_candle_time,
                theoretical_entry_price=entry,
                theoretical_entry_reason=reason,
                active_model="M15_XAU_M5_EMA20_50_BREAKOUT",
                active_model_indicators=diagnostics,
                active_model_score=1.0,
                reason=reason,
                short_average=decision.ema20,
                long_average=decision.ema50,
                swing_high=decision.previous_high,
                swing_low=decision.previous_low,
                lab_alpha_id=MODEL_15_ALPHA_ID,
                lab_alpha_version=MODEL_15_ALPHA_VERSION,
                beta_id=MODEL_15_BETA_ID,
                beta_version=MODEL_15_BETA_VERSION,
                beta_mode="TRAILING_ONLY",
                beta_reason=plan.beta_reason,
                lab_parameters=parameters,
                lab_configuration_source="MODEL_15_MANUAL_RULE",
                lab_confidence=1.0,
                lab_ict_score=100.0,
                lab_ict_grade="USER_DEFINED_DEMO",
                lab_ict_status="USER_APPROVED_DEMO_RULE",
                lab_ict_usage=plan.certification_usage,
                lab_ict_demo_allowed=True,
                entry_filter_status="OK",
                entry_filter_parameter="M15_EMA_BREAKOUT_PREVIOUS_CANDLE",
                entry_filter_reading=decision.status,
                entry_filter_reason=reason,
                research_plan_status="PLANO_VALIDO",
                research_plan_source="MODEL_15_MANUAL_RULE",
                research_plan_entry_price=entry,
                research_plan_stop=stop,
                research_plan_target=0.0,
                research_plan_risk_reward=0.0,
                research_plan_risk_pips=risk,
                research_plan_reward_pips=0.0,
                research_plan_risk_percent=plan.risk_percent,
                research_plan_reward_percent=0.0,
                research_plan_stop_reason=plan.stop_reason,
                research_plan_target_reason=plan.target_reason,
                research_plan_exit_model=MODEL_15_BETA_VERSION,
                research_plan_stop_management=MODEL_15_STOP_MANAGEMENT,
                research_plan_stop_management_parameters=parameters,
                research_plan_stop_management_reason=plan.stop_management_reason,
                dynamic_exit_policy=MODEL_15_STOP_MANAGEMENT,
                dynamic_exit_action="HOLD_POSITION",
                dynamic_exit_reason="Aguardar novo candle M5 fechado para atualizar SL.",
                dynamic_exit_confidence=1.0,
                dynamic_exit_candidate_stop=None,
                dynamic_exit_allowed_to_execute_demo=(
                    self._dynamic_exit_demo_sl_assisted_enabled()
                ),
                dynamic_exit_source="M15_PREVIOUS_CANDLE_TRAILING",
                research_plan_reason=reason,
                research_plan_rr_current=0.0,
                research_plan_rr_minimum=0.0,
                research_plan_diagnostics=diagnostics,
            ),
            plan,
        )

    def get_model16_entry_decision(
        self,
        *,
        read_only_fallback: bool = False,
    ) -> Model16EntryDecision:
        """Expoe M16; somente a UI pode reutilizar o ultimo estado auditado."""
        candles = getattr(self.mt5_market_data_service, "latest_forex_candles", {})
        rows = (
            list(candles.get((MODEL_16_SYMBOL, MODEL_16_TIMEFRAME), []) or [])
            if isinstance(candles, dict)
            else []
        )
        decision = evaluate_model16_entry(rows, pip_size=MODEL_16_PIP_SIZE)
        if read_only_fallback and len(rows) < 21:
            persisted = self._model16_decision_from_runtime_state()
            if persisted is not None:
                return persisted
            return decision
        self._persist_model16_runtime_state(decision)
        return decision

    def _model16_decision_from_runtime_state(
        self,
    ) -> Model16EntryDecision | None:
        payload = self.get_model16_runtime_state()
        status = str(payload.get("status") or "").strip()
        if not status or status == "M16_CANDLES_INSUFICIENTES":
            return None
        try:
            return Model16EntryDecision(
                direction=str(payload.get("direction") or "WAIT"),
                status=status,
                reason=str(payload.get("reason") or ""),
                current_candle_time=str(
                    payload.get("current_candle_time") or "N/D"
                ),
                previous_candle_time=str(
                    payload.get("previous_candle_time") or "N/D"
                ),
                entry_price=self._optional_float(payload.get("entry_price")),
                initial_stop=self._optional_float(payload.get("initial_stop")),
                current_price=self._optional_float(payload.get("current_price")),
                ema20=self._optional_float(payload.get("ema20")),
                previous_high=self._optional_float(payload.get("previous_high")),
                previous_low=self._optional_float(payload.get("previous_low")),
                current_high=self._optional_float(payload.get("current_high")),
                current_low=self._optional_float(payload.get("current_low")),
            )
        except (TypeError, ValueError):
            return None

    def get_model16_runtime_state(self) -> dict[str, Any]:
        """Retorna o ultimo estado compacto e persistido do M16."""
        try:
            payload = json.loads(
                _MODEL16_RUNTIME_STATE_PATH.read_text(encoding="utf-8")
            )
        except (OSError, json.JSONDecodeError):
            return {}
        return dict(payload) if isinstance(payload, dict) else {}

    def _persist_model16_runtime_state(self, decision: Model16EntryDecision) -> None:
        if os.getenv("PYTEST_CURRENT_TEST"):
            return
        payload = {
            **asdict(decision),
            "symbol": MODEL_16_SYMBOL,
            "timeframe": MODEL_16_TIMEFRAME,
            "operational_model": MT5_OPERATIONAL_MODEL_16,
            "captured_at": datetime.now(timezone.utc).isoformat(),
        }
        signature_payload = {
            key: value for key, value in payload.items() if key != "captured_at"
        }
        signature = json.dumps(
            signature_payload,
            ensure_ascii=True,
            sort_keys=True,
            default=str,
        )
        if signature == self.model16_runtime_state_signature:
            return
        if not self.model16_runtime_state_signature:
            previous = self.get_model16_runtime_state()
            previous.pop("captured_at", None)
            if previous == signature_payload:
                object.__setattr__(self, "model16_runtime_state_signature", signature)
                return
        target = _MODEL16_RUNTIME_STATE_PATH
        temporary = target.with_name(
            f"{target.name}.{os.getpid()}.{threading.get_ident()}.tmp"
        )
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            temporary.write_text(
                json.dumps(payload, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            temporary.replace(target)
        except OSError:
            try:
                temporary.unlink(missing_ok=True)
            except OSError:
                pass
            return
        object.__setattr__(self, "model16_runtime_state_signature", signature)

    def _mt5_model16_xau_m5_plan(
        self,
        row: DashboardMT5ForexSignalRowViewModel,
        fallback_plan: MT5ResearchTradePlan,
    ) -> tuple[DashboardMT5ForexSignalRowViewModel, MT5ResearchTradePlan]:
        """Materializa o M16 por preco/EMA20 sem TP fixo ou Lab pesado."""
        pair = str(row.pair or "").upper()
        if pair != MODEL_16_SYMBOL:
            reason = f"M16 opera exclusivamente {MODEL_16_SYMBOL}."
            return (
                replace(
                    row,
                    decision="WAIT",
                    timeframe=MODEL_16_TIMEFRAME,
                    theoretical_entry_direction="WAIT",
                    theoretical_entry_status="PAIR_OUTSIDE_MODEL_SCOPE",
                    theoretical_entry_price=None,
                    theoretical_entry_reason=reason,
                    research_plan_status="PAIR_OUTSIDE_MODEL_SCOPE",
                    research_plan_reason=reason,
                ),
                replace(
                    fallback_plan,
                    status="PAIR_OUTSIDE_MODEL_SCOPE",
                    entry_price=None,
                    stop=None,
                    target=None,
                    reason=reason,
                    invalid_reason="PAIR_OUTSIDE_MODEL_SCOPE",
                    invalid_fields=("symbol",),
                ),
            )

        decision = self.get_model16_entry_decision()
        parameters = model16_stop_management_parameters()
        diagnostics = (
            f"PRICE={decision.current_price if decision.current_price is not None else 'N/D'}",
            f"EMA20={decision.ema20 if decision.ema20 is not None else 'N/D'}",
            f"PREVIOUS_HIGH={decision.previous_high or 'N/D'}",
            f"PREVIOUS_LOW={decision.previous_low or 'N/D'}",
            f"CURRENT_HIGH={decision.current_high or 'N/D'}",
            f"CURRENT_LOW={decision.current_low or 'N/D'}",
            "ENTRY_BUFFER=1_PIP",
            "STOP_BUFFER=0_EXACT_EXTREME",
            "TAKE_PROFIT=DISABLED",
        )
        if not decision.ready:
            wait_plan = replace(
                fallback_plan,
                symbol=MODEL_16_SYMBOL,
                timeframe=MODEL_16_TIMEFRAME,
                direction="WAIT",
                entry_price=None,
                stop=None,
                target=None,
                risk_reward=0.0,
                status=decision.status,
                source="MODEL_16_MANUAL_RULE",
                reason=decision.reason,
                invalid_reason=decision.status,
                invalid_fields=("entry_trigger",),
                stop_management=MODEL_16_STOP_MANAGEMENT,
                stop_management_parameters=parameters,
                alpha_id=MODEL_16_ALPHA_ID,
                alpha_version=MODEL_16_ALPHA_VERSION,
                beta_id=MODEL_16_BETA_ID,
                beta_version=MODEL_16_BETA_VERSION,
                beta_mode="TRAILING_ONLY",
                diagnostics=diagnostics,
            )
            return (
                replace(
                    row,
                    timeframe=MODEL_16_TIMEFRAME,
                    lab_timeframe=MODEL_16_TIMEFRAME,
                    last_candle_time=decision.current_candle_time,
                    decision="WAIT",
                    theoretical_entry_direction="WAIT",
                    theoretical_entry_status=decision.status,
                    theoretical_entry_candle=decision.current_candle_time,
                    theoretical_entry_price=decision.entry_price,
                    theoretical_entry_reason=decision.reason,
                    active_model="M16_XAU_M5_PRICE_EMA20_BREAKOUT",
                    active_model_indicators=diagnostics,
                    reason=decision.reason,
                    short_average=decision.current_price,
                    long_average=decision.ema20,
                    swing_high=decision.previous_high,
                    swing_low=decision.previous_low,
                    lab_alpha_id=MODEL_16_ALPHA_ID,
                    lab_alpha_version=MODEL_16_ALPHA_VERSION,
                    beta_id=MODEL_16_BETA_ID,
                    beta_version=MODEL_16_BETA_VERSION,
                    beta_mode="TRAILING_ONLY",
                    beta_reason="SL acompanha o extremo exato do candle M5 anterior.",
                    lab_parameters=parameters,
                    lab_configuration_source="MODEL_16_MANUAL_RULE",
                    entry_filter_status="AGUARDANDO",
                    entry_filter_parameter="M16_PRICE_EMA20_BREAKOUT_PREVIOUS_CANDLE",
                    entry_filter_reading=decision.status,
                    entry_filter_reason=decision.reason,
                    research_plan_status=decision.status,
                    research_plan_source="MODEL_16_MANUAL_RULE",
                    research_plan_entry_price=decision.entry_price,
                    research_plan_stop=decision.initial_stop,
                    research_plan_target=None,
                    research_plan_risk_reward=0.0,
                    research_plan_stop_management=MODEL_16_STOP_MANAGEMENT,
                    research_plan_stop_management_parameters=parameters,
                    research_plan_reason=decision.reason,
                    research_plan_diagnostics=diagnostics,
                ),
                wait_plan,
            )

        entry = float(decision.entry_price or 0.0)
        stop = float(decision.initial_stop or 0.0)
        risk = abs(entry - stop)
        reason = decision.reason
        plan = MT5ResearchTradePlan(
            symbol=MODEL_16_SYMBOL,
            timeframe=MODEL_16_TIMEFRAME,
            direction=decision.direction,
            entry_price=entry,
            stop=stop,
            target=0.0,
            risk_reward=0.0,
            stop_multiplier=0.0,
            exit_model=MODEL_16_BETA_VERSION,
            exit_score=0.0,
            exit_candidates=1,
            status="PLANO_VALIDO",
            risk_pips=risk,
            reward_pips=0.0,
            risk_percent=abs(risk / entry) if entry else 0.0,
            reward_percent=0.0,
            stop_reason="Extremo oposto exato do candle M5 anterior.",
            target_reason="M16 nao usa TP fixo; saida exclusivamente pelo SL movel.",
            stop_management=MODEL_16_STOP_MANAGEMENT,
            stop_management_parameters=parameters,
            stop_management_reason=(
                "A cada candle M5 fechado, usar seu extremo e mover o SL "
                "somente quando ficar mais protetivo."
            ),
            alpha_id=MODEL_16_ALPHA_ID,
            alpha_version=MODEL_16_ALPHA_VERSION,
            beta_id=MODEL_16_BETA_ID,
            beta_version=MODEL_16_BETA_VERSION,
            beta_mode="TRAILING_ONLY",
            beta_reason="Sem TP e sem Full Exit; encerramento pelo SL movel.",
            source="MODEL_16_MANUAL_RULE",
            reason=reason,
            rr_current=0.0,
            rr_minimum=0.0,
            diagnostics=diagnostics,
            certification_score=100.0,
            certification_grade="USER_DEFINED_DEMO",
            certification_status="USER_APPROVED_DEMO_RULE",
            certification_usage="Regra manual autorizada exclusivamente para MT5 Demo.",
            certification_demo_allowed=True,
        )
        return (
            replace(
                row,
                timeframe=MODEL_16_TIMEFRAME,
                lab_timeframe=MODEL_16_TIMEFRAME,
                last_candle_time=decision.current_candle_time,
                decision=decision.direction,
                theoretical_entry_direction=decision.direction,
                theoretical_entry_status="SINAL_TEORICO",
                theoretical_entry_candle=decision.current_candle_time,
                theoretical_entry_price=entry,
                theoretical_entry_reason=reason,
                active_model="M16_XAU_M5_PRICE_EMA20_BREAKOUT",
                active_model_indicators=diagnostics,
                active_model_score=1.0,
                reason=reason,
                short_average=decision.current_price,
                long_average=decision.ema20,
                swing_high=decision.previous_high,
                swing_low=decision.previous_low,
                lab_alpha_id=MODEL_16_ALPHA_ID,
                lab_alpha_version=MODEL_16_ALPHA_VERSION,
                beta_id=MODEL_16_BETA_ID,
                beta_version=MODEL_16_BETA_VERSION,
                beta_mode="TRAILING_ONLY",
                beta_reason=plan.beta_reason,
                lab_parameters=parameters,
                lab_configuration_source="MODEL_16_MANUAL_RULE",
                lab_confidence=1.0,
                lab_ict_score=100.0,
                lab_ict_grade="USER_DEFINED_DEMO",
                lab_ict_status="USER_APPROVED_DEMO_RULE",
                lab_ict_usage=plan.certification_usage,
                lab_ict_demo_allowed=True,
                entry_filter_status="OK",
                entry_filter_parameter="M16_PRICE_EMA20_BREAKOUT_PREVIOUS_CANDLE",
                entry_filter_reading=decision.status,
                entry_filter_reason=reason,
                research_plan_status="PLANO_VALIDO",
                research_plan_source="MODEL_16_MANUAL_RULE",
                research_plan_entry_price=entry,
                research_plan_stop=stop,
                research_plan_target=0.0,
                research_plan_risk_reward=0.0,
                research_plan_risk_pips=risk,
                research_plan_reward_pips=0.0,
                research_plan_risk_percent=plan.risk_percent,
                research_plan_reward_percent=0.0,
                research_plan_stop_reason=plan.stop_reason,
                research_plan_target_reason=plan.target_reason,
                research_plan_exit_model=MODEL_16_BETA_VERSION,
                research_plan_stop_management=MODEL_16_STOP_MANAGEMENT,
                research_plan_stop_management_parameters=parameters,
                research_plan_stop_management_reason=plan.stop_management_reason,
                dynamic_exit_policy=MODEL_16_STOP_MANAGEMENT,
                dynamic_exit_action="HOLD_POSITION",
                dynamic_exit_reason="Aguardar novo candle M5 fechado para atualizar SL.",
                dynamic_exit_confidence=1.0,
                dynamic_exit_candidate_stop=None,
                dynamic_exit_allowed_to_execute_demo=(
                    self._dynamic_exit_demo_sl_assisted_enabled()
                ),
                dynamic_exit_source="M16_PREVIOUS_CANDLE_TRAILING",
                research_plan_reason=reason,
                research_plan_rr_current=0.0,
                research_plan_rr_minimum=0.0,
                research_plan_diagnostics=diagnostics,
            ),
            plan,
        )

    def _mt5_dynamic_exit_variant_from_source(
        self,
        source_row: DashboardMT5ForexSignalRowViewModel,
        source_plan: MT5ResearchTradePlan,
        *,
        operational_model: str,
    ) -> tuple[DashboardMT5ForexSignalRowViewModel, MT5ResearchTradePlan]:
        """Copy one entry plan and change only its post-entry exit contract."""
        spec = dynamic_exit_model_spec(operational_model)
        if spec is None:
            return source_row, source_plan
        parameters = dynamic_exit_parameters(
            dict(source_plan.stop_management_parameters or {})
        )
        parameters.update(
            {
                "dynamic_exit_source_model": spec.source_model_id,
                "dynamic_exit_source_number": spec.source_number,
            }
        )
        reason = (
            f"{spec.short_name} preserva integralmente a entrada, o SL inicial e "
            f"o TP do {spec.source_short_name}; apos a abertura, o Position "
            "Manager pode somente manter ou tornar o SL mais protetivo."
        )
        diagnostics = tuple(source_plan.diagnostics) + (
            f"DYNAMIC_EXIT_SOURCE={spec.source_short_name}",
            "DYNAMIC_EXIT_POLICY=DYNAMIC_PROTECT_ONLY",
            "EARLY_EXIT=DISABLED",
            "FULL_EXIT=DISABLED",
        )
        transformed_plan = replace(
            source_plan,
            exit_model=spec.beta_version,
            stop_management=DYNAMIC_EXIT_POLICY,
            stop_management_parameters=parameters,
            stop_management_reason=reason,
            beta_id=spec.beta_id,
            beta_version=spec.beta_version,
            beta_mode=DYNAMIC_EXIT_BETA_MODE,
            beta_reason=reason,
            diagnostics=diagnostics,
        )
        transformed_row = replace(
            source_row,
            active_model=(
                f"{spec.short_name}_DYNAMIC_FROM_{spec.source_short_name} | "
                f"{source_row.active_model}"
            ),
            active_model_indicators=tuple(source_row.active_model_indicators)
            + (
                f"ENTRY_SOURCE={spec.source_short_name}",
                "EXIT=DYNAMIC_PROTECT_ONLY",
            ),
            beta_id=spec.beta_id,
            beta_version=spec.beta_version,
            beta_mode=DYNAMIC_EXIT_BETA_MODE,
            beta_reason=reason,
            research_plan_exit_model=spec.beta_version,
            research_plan_stop_management=DYNAMIC_EXIT_POLICY,
            research_plan_stop_management_parameters=parameters,
            research_plan_stop_management_reason=reason,
            dynamic_exit_policy=DYNAMIC_EXIT_POLICY,
            dynamic_exit_action="HOLD_POSITION",
            dynamic_exit_reason=(
                "Aguardar 1.50R; depois permitir break-even ou ATR trailing "
                "somente quando o novo SL for mais protetivo."
            ),
            dynamic_exit_confidence=0.55,
            dynamic_exit_candidate_stop=None,
            dynamic_exit_allowed_to_execute_demo=(
                self._dynamic_exit_demo_sl_assisted_enabled()
            ),
            dynamic_exit_source=(
                f"{spec.short_name}_DYNAMIC_FROM_{spec.source_short_name}"
            ),
            research_plan_diagnostics=diagnostics,
        )
        return transformed_row, transformed_plan

    def _mt5_scoped_m1_plan(
        self,
        row: DashboardMT5ForexSignalRowViewModel,
        plan: MT5ResearchTradePlan,
        *,
        model_id: str,
        allowed_pairs: tuple[str, ...],
        scope_label: str,
    ) -> tuple[DashboardMT5ForexSignalRowViewModel, MT5ResearchTradePlan]:
        """Reuse the M1 Lab plan while keeping market groups isolated."""
        pair = str(row.pair or "").upper()
        if pair not in set(allowed_pairs):
            reason = f"{pair} nao pertence ao escopo {scope_label}."
            return (
                replace(
                    row,
                    decision="WAIT",
                    theoretical_entry_status="PAIR_OUTSIDE_MODEL_SCOPE",
                    theoretical_entry_direction="WAIT",
                    theoretical_entry_price=None,
                    theoretical_entry_reason=reason,
                    research_plan_status="PAIR_OUTSIDE_MODEL_SCOPE",
                    research_plan_reason=reason,
                ),
                replace(
                    plan,
                    status="PAIR_OUTSIDE_MODEL_SCOPE",
                    entry_price=None,
                    stop=None,
                    target=None,
                    reason=reason,
                    invalid_reason="PAIR_OUTSIDE_MODEL_SCOPE",
                    invalid_fields=("symbol",),
                ),
            )
        if model_id == MT5_OPERATIONAL_MODEL_1:
            return row, plan
        return (
            replace(
                row,
                active_model=f"{scope_label} | {row.active_model}",
                active_model_indicators=tuple(row.active_model_indicators)
                + (f"MODEL_SCOPE={scope_label}",),
                lab_configuration_source=(
                    f"{scope_label} | {row.lab_configuration_source}"
                ),
            ),
            plan,
        )

    def _mt5_lab_operational_plan(
        self,
        row: DashboardMT5ForexSignalRowViewModel,
        fallback_plan: MT5ResearchTradePlan,
        model_id: str,
        *,
        allow_demo_forward_override: bool = False,
    ) -> tuple[DashboardMT5ForexSignalRowViewModel, MT5ResearchTradePlan]:
        """Materializa no MT5 o vencedor pesquisado, sem reinterpretar a Alpha."""
        winner = self.lab_operational_model_service.winner(model_id, row.pair)
        if winner is None:
            return self._mt5_lab_operational_wait(
                row,
                fallback_plan,
                model_id=model_id,
                status="PAIR_NOT_IN_LAB_MODEL",
                reason="Par ausente do modelo operacional pesquisado no Lab.",
            )
        if (
            not bool(winner.get("demo_forward_enabled", False))
            and not allow_demo_forward_override
        ):
            return self._mt5_lab_operational_wait(
                row,
                fallback_plan,
                model_id=model_id,
                status=str(winner.get("parity_status") or "BLOCKED_BY_EXECUTABLE_PARITY"),
                reason=str(
                    winner.get("parity_reason")
                    or "Plano bloqueado pela paridade executavel do Lab."
                ),
                winner=winner,
            )
        source_model = str(winner.get("source_model") or "").upper().replace("-P", "")
        if model_id == MT5_OPERATIONAL_MODEL_5 and source_model == "M1":
            return self._mt5_lab_operational_m1_delegate(row, fallback_plan, winner)

        candles_by_market = getattr(
            self.mt5_market_data_service,
            "latest_forex_candles",
            {},
        )
        decision = self.lab_operational_model_service.evaluate(
            model_id=model_id,
            pair=row.pair,
            candles_by_market=(
                candles_by_market if isinstance(candles_by_market, dict) else {}
            ),
            current_price=row.last_price,
            server_timestamp=self._mt5_server_timestamp(row.pair),
            market_row=row,
            demo_forward_override=allow_demo_forward_override,
        )
        self.lab_operational_decision_cache[
            (str(model_id).upper(), str(row.pair).upper())
        ] = decision
        if not decision.ready:
            return self._mt5_lab_operational_wait(
                row,
                fallback_plan,
                model_id=model_id,
                status=decision.status,
                reason=decision.reason,
                winner=winner,
                diagnostics=decision.diagnostics,
                signal_candle=decision.signal_candle_time,
            )

        entry = float(decision.entry_price or 0.0)
        stop = float(decision.stop or 0.0)
        target = float(decision.target or 0.0)
        risk = abs(entry - stop)
        reward = abs(target - entry)
        parameters = self._mt5_lab_operational_parameters(
            model_id,
            winner,
            signal_candle=decision.signal_candle_time,
        )
        model_label = self.lab_operational_model_service.model_label(model_id)
        beta_id = f"BETA_LAB_{model_label}_FIXED"
        beta_version = f"{beta_id}_V1"
        holdout = dict(winner.get("holdout_next_open") or {})
        is_m21_mirror = model_label == "M21"
        is_m22_mirror = model_label == "M22"
        transformed_plan = MT5ResearchTradePlan(
            symbol=row.pair,
            timeframe=decision.timeframe,
            direction=decision.direction,
            entry_price=entry,
            stop=stop,
            target=target,
            risk_reward=float(decision.risk_reward),
            stop_multiplier=float(
                decision.parameters.get("stop_factor", 0.0) or 0.0
            ),
            exit_model=beta_version,
            exit_score=float(holdout.get("profit_factor", 0.0) or 0.0),
            exit_candidates=1,
            status="PLANO_VALIDO",
            risk_pips=risk,
            reward_pips=reward,
            risk_percent=abs(risk / entry) if entry else 0.0,
            reward_percent=abs(reward / entry) if entry else 0.0,
            stop_reason=(
                "SL M21 colocado no nivel que seria o TP do M19."
                if is_m21_mirror
                else (
                    "SL M22 colocado no nivel que seria o TP do M9."
                    if is_m22_mirror
                    else "SL inicial fixo reproduzido do modelo vencedor do Lab."
                )
            ),
            target_reason=(
                "TP M21 colocado no nivel que seria o SL do M19."
                if is_m21_mirror
                else (
                    "TP M22 colocado no nivel que seria o SL do M9."
                    if is_m22_mirror
                    else "TP fixo reproduzido pelo RR vencedor do Lab."
                )
            ),
            stop_management=LAB_FIXED_EXIT_POLICY,
            stop_management_parameters=parameters,
            stop_management_reason=(
                "Position Manager apenas audita este contrato; nao move SL e nao "
                "encerra antes do SL/TP pesquisado."
            ),
            alpha_id=decision.alpha_id,
            alpha_version="LAB_OPERATIONAL_MANIFEST_V2",
            beta_id=beta_id,
            beta_version=beta_version,
            beta_mode="FIXED_SL_TP",
            beta_reason=(
                "M21 preserva a troca direta SL/TP do plano M19 espelhado."
                if is_m21_mirror
                else (
                    "M22 preserva a troca direta SL/TP do plano M9 espelhado."
                    if is_m22_mirror
                    else "Saida fixa identica ao contrato de paridade executavel."
                )
            ),
            source="RESEARCH_LAB",
            reason=decision.reason,
            rr_current=float(decision.risk_reward),
            rr_minimum=float(decision.risk_reward),
            diagnostics=tuple(decision.diagnostics),
            certification_score=100.0,
            certification_grade="PARITY_DEMO",
            certification_status=str(
                winner.get("parity_status") or "DEMO_PARITY_APPROVED"
            ),
            certification_usage="Modelo do Lab liberado exclusivamente para MT5 Demo.",
            certification_demo_allowed=True,
        )
        historical_confirmation = float(holdout.get("win_rate", 0.0) or 0.0)
        transformed_row = replace(
            row,
            timeframe=decision.timeframe,
            lab_timeframe=decision.timeframe,
            last_candle_time=decision.current_bar_time,
            decision=decision.direction,
            theoretical_entry_direction=decision.direction,
            theoretical_entry_status="SINAL_TEORICO",
            theoretical_entry_candle=decision.signal_candle_time,
            theoretical_entry_price=entry,
            theoretical_entry_reason=decision.reason,
            active_model=(
                f"{model_label}_{decision.source_model}_{decision.family}_"
                f"{decision.alpha_id}"
            ),
            active_model_score=transformed_plan.exit_score,
            active_model_indicators=tuple(decision.diagnostics),
            reason=decision.reason,
            atr=decision.atr,
            lab_alpha_id=decision.alpha_id,
            lab_alpha_version="LAB_OPERATIONAL_MANIFEST_V2",
            beta_id=beta_id,
            beta_version=beta_version,
            beta_mode="FIXED_SL_TP",
            beta_reason=transformed_plan.beta_reason,
            lab_parameters=parameters,
            lab_configuration_source="RESEARCH_LAB_OPERATIONAL_MANIFEST",
            lab_confidence=historical_confirmation,
            lab_ict_score=100.0,
            lab_ict_grade="PARITY_DEMO",
            lab_ict_status=transformed_plan.certification_status,
            lab_ict_usage=transformed_plan.certification_usage,
            lab_ict_demo_allowed=True,
            lab_ict_rejection_reasons=(),
            entry_filter_status="OK",
            entry_filter_parameter="LAB_CANONICAL_CLOSED_CANDLE_SIGNAL",
            entry_filter_reading=decision.status,
            entry_filter_reason=(
                "Sessao, regime e indicadores ja foram avaliados pela Alpha canonica."
            ),
            research_plan_status="PLANO_VALIDO",
            research_plan_source="RESEARCH_LAB",
            research_plan_entry_price=entry,
            research_plan_stop=stop,
            research_plan_target=target,
            research_plan_risk_reward=float(decision.risk_reward),
            research_plan_stop_multiplier=transformed_plan.stop_multiplier,
            research_plan_exit_model=beta_version,
            research_plan_exit_score=transformed_plan.exit_score,
            research_plan_exit_candidates=1,
            research_plan_risk_pips=risk,
            research_plan_reward_pips=reward,
            research_plan_risk_percent=transformed_plan.risk_percent,
            research_plan_reward_percent=transformed_plan.reward_percent,
            research_plan_stop_reason=transformed_plan.stop_reason,
            research_plan_target_reason=transformed_plan.target_reason,
            research_plan_stop_management=LAB_FIXED_EXIT_POLICY,
            research_plan_stop_management_parameters=parameters,
            research_plan_stop_management_reason=(
                transformed_plan.stop_management_reason
            ),
            dynamic_exit_policy=LAB_FIXED_EXIT_POLICY,
            dynamic_exit_action="KEEP_ORIGINAL_PLAN",
            dynamic_exit_reason="Aguardar SL ou TP fixos do replay pesquisado.",
            dynamic_exit_confidence=1.0,
            dynamic_exit_candidate_stop=None,
            dynamic_exit_allowed_to_execute_demo=False,
            dynamic_exit_source="LAB_FIXED_EXIT_CONTRACT",
            research_plan_reason=decision.reason,
            research_plan_rr_current=float(decision.risk_reward),
            research_plan_rr_minimum=float(decision.risk_reward),
            research_plan_diagnostics=tuple(decision.diagnostics),
        )
        return transformed_row, transformed_plan

    def _mt5_lab_operational_m1_delegate(
        self,
        row: DashboardMT5ForexSignalRowViewModel,
        fallback_plan: MT5ResearchTradePlan,
        winner: dict[str, Any],
    ) -> tuple[DashboardMT5ForexSignalRowViewModel, MT5ResearchTradePlan]:
        expected_alpha = str(winner.get("alpha_id") or "").upper()
        expected_timeframe = str(winner.get("timeframe") or "H1").upper()
        if (
            str(row.lab_alpha_id or "").upper() != expected_alpha
            or str(row.timeframe or "").upper() != expected_timeframe
            or str(row.decision or "").upper() not in {"BUY", "SELL"}
            or fallback_plan.status != "PLANO_VALIDO"
            or fallback_plan.entry_price is None
            or fallback_plan.stop is None
            or fallback_plan.target is None
        ):
            return self._mt5_lab_operational_wait(
                row,
                fallback_plan,
                model_id=MT5_OPERATIONAL_MODEL_5,
                status="M1_DELEGATE_NOT_READY",
                reason=(
                    f"M5 aguarda o plano M1 {expected_alpha}/{expected_timeframe} "
                    "valido no candle atual."
                ),
                winner=winner,
            )
        parameters = self._mt5_lab_operational_parameters(
            MT5_OPERATIONAL_MODEL_5,
            winner,
            signal_candle=row.theoretical_entry_candle,
        )
        beta_id = "BETA_LAB_M5_FIXED"
        beta_version = f"{beta_id}_V1"
        transformed_plan = replace(
            fallback_plan,
            stop_management=LAB_FIXED_EXIT_POLICY,
            stop_management_parameters=parameters,
            stop_management_reason=(
                "M5 delegou ao vencedor M1; Position Manager apenas audita e "
                "preserva SL/TP originais."
            ),
            exit_model=beta_version,
            beta_id=beta_id,
            beta_version=beta_version,
            beta_mode="FIXED_SL_TP",
            beta_reason="M5 preserva a entrada e a saida fixa do vencedor M1.",
            source="RESEARCH_LAB",
            diagnostics=tuple(fallback_plan.diagnostics)
            + ("M5_SOURCE_MODEL=M1", f"FIXED_EXIT_POLICY={LAB_FIXED_EXIT_POLICY}"),
            certification_demo_allowed=True,
            certification_status="DELEGATE_TO_LAB_M1",
            certification_usage="M5/M1 liberado exclusivamente para MT5 Demo.",
        )
        reason = (
            f"M5 usa o vencedor M1 {expected_alpha}/{expected_timeframe}; "
            "Trade Plan e SL/TP foram preservados."
        )
        return (
            replace(
                row,
                active_model=f"M5_M1_{expected_alpha} | {row.active_model}",
                reason=reason,
                theoretical_entry_reason=reason,
                beta_id=beta_id,
                beta_version=beta_version,
                beta_mode="FIXED_SL_TP",
                beta_reason=transformed_plan.beta_reason,
                lab_parameters=parameters,
                lab_configuration_source="RESEARCH_LAB_OPERATIONAL_MANIFEST",
                lab_ict_demo_allowed=True,
                entry_filter_status="OK",
                entry_filter_parameter="M5_DELEGATE_TO_LAB_M1",
                entry_filter_reading="APPROVED",
                entry_filter_reason="M5 usa o gatilho canonico do vencedor M1.",
                research_plan_exit_model=beta_version,
                research_plan_stop_management=LAB_FIXED_EXIT_POLICY,
                research_plan_stop_management_parameters=parameters,
                research_plan_stop_management_reason=(
                    transformed_plan.stop_management_reason
                ),
                dynamic_exit_policy=LAB_FIXED_EXIT_POLICY,
                dynamic_exit_action="KEEP_ORIGINAL_PLAN",
                dynamic_exit_reason="M5/M1: aguardar SL ou TP fixos.",
                dynamic_exit_candidate_stop=None,
                dynamic_exit_allowed_to_execute_demo=False,
                dynamic_exit_source="LAB_FIXED_EXIT_CONTRACT",
                research_plan_reason=reason,
                research_plan_diagnostics=transformed_plan.diagnostics,
            ),
            transformed_plan,
        )

    def _mt5_lab_operational_wait(
        self,
        row: DashboardMT5ForexSignalRowViewModel,
        fallback_plan: MT5ResearchTradePlan,
        *,
        model_id: str,
        status: str,
        reason: str,
        winner: dict[str, Any] | None = None,
        diagnostics: tuple[str, ...] = (),
        signal_candle: object = "N/D",
    ) -> tuple[DashboardMT5ForexSignalRowViewModel, MT5ResearchTradePlan]:
        values = winner or {}
        timeframe = str(values.get("timeframe") or row.timeframe or "M1").upper()
        alpha_id = str(values.get("alpha_id") or row.lab_alpha_id or "N/D")
        parameters = self._mt5_lab_operational_parameters(
            model_id,
            values,
            signal_candle=signal_candle,
        )
        model_label = self.lab_operational_model_service.model_label(model_id)
        transformed_row = replace(
            row,
            timeframe=timeframe,
            lab_timeframe=timeframe,
            decision="WAIT",
            theoretical_entry_direction="WAIT",
            theoretical_entry_status=status,
            theoretical_entry_reason=reason,
            theoretical_entry_price=None,
            active_model=f"{model_label}_{status}_{alpha_id}",
            reason=reason,
            lab_alpha_id=alpha_id,
            lab_alpha_version="LAB_OPERATIONAL_MANIFEST_V2",
            lab_parameters=parameters,
            lab_configuration_source="RESEARCH_LAB_OPERATIONAL_MANIFEST",
            entry_filter_status=(
                "OK" if bool(values.get("demo_forward_enabled", False)) else "BLOQUEADO"
            ),
            entry_filter_parameter="LAB_EXECUTABLE_PARITY_AND_SIGNAL",
            entry_filter_reading=status,
            entry_filter_reason=reason,
            research_plan_status=status,
            research_plan_reason=reason,
            research_plan_diagnostics=tuple(diagnostics) + (f"LAB_STATUS={status}",),
        )
        return transformed_row, fallback_plan

    def _mt5_lab_operational_parameters(
        self,
        model_id: str,
        winner: dict[str, Any],
        *,
        signal_candle: object = "N/D",
    ) -> dict[str, str]:
        model_label = self.lab_operational_model_service.model_label(model_id)
        parameters = {
            str(key): str(value)
            for key, value in dict(winner.get("parameters") or {}).items()
        }
        parameters.update(
            {
                "alpha": str(winner.get("alpha_id") or parameters.get("alpha") or "N/D"),
                "alpha_version": "LAB_OPERATIONAL_MANIFEST_V2",
                "source_model": str(winner.get("source_model") or model_label),
                "timeframe": str(winner.get("timeframe") or "N/D"),
                "stop_management": LAB_FIXED_EXIT_POLICY,
                "beta_id": f"BETA_LAB_{model_label}_FIXED",
                "beta_version": f"BETA_LAB_{model_label}_FIXED_V1",
                "beta_mode": "FIXED_SL_TP",
                "entry_contract": str(
                    winner.get("entry_contract")
                    or "CLOSED_CANDLE_SIGNAL_NEXT_LIVE_PRICE"
                ),
                "parity_status": str(winner.get("parity_status") or "N/D"),
                "signal_candle": str(signal_candle or "N/D"),
                "position_manager": "AUDIT_ONLY_NO_SL_MOVE_NO_FULL_EXIT",
            }
        )
        return parameters

    def _mt5_model5_price_action_plan(
        self,
        row: DashboardMT5ForexSignalRowViewModel,
        fallback_plan: MT5ResearchTradePlan,
    ) -> tuple[DashboardMT5ForexSignalRowViewModel, MT5ResearchTradePlan]:
        decision = PriceActionSimpleModel().evaluate(
            PriceActionInput(
                symbol=row.pair,
                timeframe=MT5_OPERATIONAL_MODEL_5_ENTRY_TIMEFRAME,
                last_price=row.last_price,
                pivot=row.pivot,
                support=row.support,
                resistance=row.resistance,
                swing_high=row.swing_high,
                swing_low=row.swing_low,
                short_average=row.short_average,
                long_average=row.long_average,
                atr=row.atr,
                spread=row.spread,
                confirmation_status=row.theoretical_entry_status,
                confirmation_direction=row.theoretical_entry_direction or row.decision,
            )
        )
        if not decision.ready:
            reason = decision.reason or "M5 aguardando Price Action."
            return (
                replace(
                    row,
                    decision="WAIT",
                    theoretical_entry_direction="WAIT",
                    active_model=f"MODELO5_PRICE_ACTION | {decision.status}",
                    reason=reason,
                    theoretical_entry_reason=reason,
                    research_plan_reason=reason,
                    research_plan_diagnostics=decision.diagnostics
                    + decision.blocking_reasons,
                ),
                fallback_plan,
            )
        transformed_row = replace(
            row,
            timeframe=MT5_OPERATIONAL_MODEL_5_ENTRY_TIMEFRAME,
            decision=decision.direction,
            theoretical_entry_direction=decision.direction,
            theoretical_entry_status="SINAL_TEORICO",
            theoretical_entry_price=decision.entry_price,
            active_model="MODELO5_PRICE_ACTION_SIMPLE",
            reason=decision.reason,
            theoretical_entry_reason=decision.reason,
            lab_alpha_id="ALPHAPRICE5",
            lab_alpha_version="PRICE_ACTION_SIMPLE_V1",
            beta_id="BETAPRICE5",
            beta_version="BETAPRICE5_PRICE_ACTION_STRUCTURE_EXIT",
            beta_mode="STRUCTURE_EXIT",
            beta_reason=(
                "M5 usa saida Price Action: alvo estrutural, protecao por novo "
                "pivo e invalidacao estrutural."
            ),
            lab_parameters={
                "alpha": "ALPHAPRICE5",
                "alpha_version": "PRICE_ACTION_SIMPLE_V1",
                "beta_id": "BETAPRICE5",
                "beta_version": "BETAPRICE5_PRICE_ACTION_STRUCTURE_EXIT",
                "beta_mode": "STRUCTURE_EXIT",
                "timeframe": MT5_OPERATIONAL_MODEL_5_ENTRY_TIMEFRAME,
                "rr": f"{decision.risk_reward:.4f}",
                "stop_management": "PRICE_ACTION_STRUCTURE_MANAGER",
                "market_structure": decision.market_structure,
                "interest_zone": decision.interest_zone,
                "confirmation_type": decision.confirmation_type,
            },
            lab_confidence=max(row.lab_confidence, 0.50),
            active_model_score=max(row.active_model_score, decision.risk_reward),
            research_plan_status="PLANO_VALIDO",
            research_plan_entry_price=decision.entry_price,
            research_plan_stop=decision.stop,
            research_plan_target=decision.target,
            research_plan_risk_reward=decision.risk_reward,
            research_plan_exit_model="BETAPRICE5_PRICE_ACTION_STRUCTURE_EXIT",
            research_plan_stop_reason=decision.stop_reason,
            research_plan_target_reason=decision.target_reason,
            research_plan_stop_management="PRICE_ACTION_STRUCTURE_MANAGER",
            research_plan_stop_management_parameters={
                "modelo_operacional": MT5_OPERATIONAL_MODEL_5,
                "market_structure": decision.market_structure,
                "interest_zone": decision.interest_zone,
                "confirmation_type": decision.confirmation_type,
            },
            research_plan_stop_management_reason=(
                "M5 acompanha novos pivos e invalida por fechamento estrutural; "
                "nao move para break-even imediatamente."
            ),
            research_plan_reason=decision.reason,
            research_plan_rr_current=decision.risk_reward,
            research_plan_rr_minimum=PriceActionSimpleModel.minimum_risk_reward,
            research_plan_diagnostics=decision.diagnostics,
        )
        entry = float(decision.entry_price or 0.0)
        stop = float(decision.stop or 0.0)
        target = float(decision.target or 0.0)
        transformed_plan = MT5ResearchTradePlan(
            symbol=row.pair,
            timeframe=MT5_OPERATIONAL_MODEL_5_ENTRY_TIMEFRAME,
            direction=decision.direction,
            entry_price=entry,
            stop=stop,
            target=target,
            risk_reward=decision.risk_reward,
            stop_multiplier=0.0,
            exit_model="BETAPRICE5_PRICE_ACTION_STRUCTURE_EXIT",
            exit_score=decision.risk_reward,
            exit_candidates=1,
            status="PLANO_VALIDO",
            risk_pips=abs(entry - stop),
            reward_pips=abs(target - entry),
            risk_percent=abs((entry - stop) / entry) if entry else 0.0,
            reward_percent=abs((target - entry) / entry) if entry else 0.0,
            stop_reason=decision.stop_reason,
            target_reason=decision.target_reason,
            stop_management="PRICE_ACTION_STRUCTURE_MANAGER",
            stop_management_parameters={
                "modelo_operacional": MT5_OPERATIONAL_MODEL_5,
                "market_structure": decision.market_structure,
                "interest_zone": decision.interest_zone,
                "confirmation_type": decision.confirmation_type,
            },
            stop_management_reason=(
                "M5 Price Action: stop estrutural inicial; protecao posterior por "
                "novo pivo confirmado e invalidacao estrutural."
            ),
            alpha_id="ALPHAPRICE5",
            alpha_version="PRICE_ACTION_SIMPLE_V1",
            beta_id="BETAPRICE5",
            beta_version="BETAPRICE5_PRICE_ACTION_STRUCTURE_EXIT",
            beta_mode="STRUCTURE_EXIT",
            beta_reason="Saida M5 baseada em alvo ou perda confirmada da estrutura.",
            source="PRICE_ACTION_MODEL",
            reason=decision.reason,
            rr_current=decision.risk_reward,
            rr_minimum=PriceActionSimpleModel.minimum_risk_reward,
            diagnostics=decision.diagnostics,
            certification_score=100.0,
            certification_grade="M5",
            certification_status="PRICE_ACTION_READY",
            certification_usage="M5 Price Action liberado para Demo quando gates estiverem OK.",
            certification_demo_allowed=True,
        )
        return transformed_row, transformed_plan

    def _mt5_model6_original_decision(
        self,
        pair: str,
        *,
        current_price: object = None,
        candles_by_market: dict[tuple[str, str], object] | None = None,
    ) -> LabOperationalDecision:
        """Reproduz o Trend Momentum original no ultimo candle M1 fechado."""
        normalized_pair = str(pair or "").upper()
        candle_cache = candles_by_market
        if candle_cache is None:
            value = getattr(self.mt5_market_data_service, "latest_forex_candles", {})
            candle_cache = value if isinstance(value, dict) else {}
        candles = list(
            (candle_cache or {}).get((normalized_pair, MODEL_6_TIMEFRAME), []) or []
        )
        minimum_candles = original_trend_momentum_configuration().slow_ma_period + 2
        if len(candles) < minimum_candles:
            return LabOperationalDecision(
                model_id=MT5_OPERATIONAL_MODEL_6,
                pair=normalized_pair,
                timeframe=MODEL_6_TIMEFRAME,
                status="INSUFFICIENT_LIVE_CANDLES",
                ready=False,
                reason=(
                    f"M6 original exige ao menos {minimum_candles} candles M1; "
                    f"recebeu {len(candles)}. O cache solicita {MODEL_6_CANDLES}."
                ),
                alpha_id=MODEL_6_ALPHA_ID,
                family="TREND_MOMENTUM",
                source_model="M6_ORIGINAL_MARCO_ZERO",
                parameters=original_trend_momentum_parameters(),
                diagnostics=(f"CANDLES_RECEIVED={len(candles)}",),
                parity_status="DEMO_BASELINE_APPROVED",
            )

        closed_candles = candles[:-1]
        signal_candle_time = str(getattr(closed_candles[-1], "data", "N/D"))
        current_bar_time = str(getattr(candles[-1], "data", "N/D"))
        analysis = self.mt5_market_data_service._analyze_pair(
            normalized_pair,
            closed_candles,
            original_trend_momentum_configuration(),
            microstructure={},
            timeframe=MODEL_6_TIMEFRAME,
            configured_candles=MODEL_6_CANDLES,
            requested_candles=MODEL_6_CANDLES,
            last_update=current_bar_time,
            recalculate_research=False,
        )
        parameters: dict[str, Any] = {
            **original_trend_momentum_parameters(),
            "trend": str(getattr(analysis, "trend", "INDEFINIDA")),
            "momentum": getattr(analysis, "momentum", None),
            "volatility": getattr(analysis, "volatility", None),
            "rsi": getattr(analysis, "rsi", None),
            "short_average": getattr(analysis, "short_average", None),
            "long_average": getattr(analysis, "long_average", None),
            "mid_average": getattr(analysis, "mid_average", None),
            "ema_fast": getattr(analysis, "ema_fast", None),
            "ema_mid": getattr(analysis, "ema_mid", None),
            "ema_slow": getattr(analysis, "ema_slow", None),
            "atr": getattr(analysis, "atr", None),
            "support": getattr(analysis, "support", None),
            "resistance": getattr(analysis, "resistance", None),
            "swing_high": getattr(analysis, "swing_high", None),
            "swing_low": getattr(analysis, "swing_low", None),
        }
        diagnostics = (
            f"TREND={parameters['trend']}",
            f"MA20={float(parameters['short_average'] or 0.0):.8f}",
            f"MA50={float(parameters['long_average'] or 0.0):.8f}",
            f"MOMENTUM10={float(parameters['momentum'] or 0.0):.8f}",
            f"VOLATILITY20={float(parameters['volatility'] or 0.0):.8f}",
            f"RSI14={float(parameters['rsi'] or 0.0):.4f}",
            f"ATR20={float(parameters['atr'] or 0.0):.8f}",
            f"VOLATILITY_MIN={original_trend_momentum_configuration().volatility_low_threshold:.8f}",
            f"CANDLES_RECEIVED={len(candles)}",
        )
        direction = str(getattr(analysis, "decision", "WAIT") or "WAIT").upper()
        entry = self._optional_float(current_price)
        if entry is None or entry <= 0:
            entry = self._optional_float(getattr(candles[-1], "fechamento", None))
        atr = self._optional_float(getattr(analysis, "atr", None))
        if direction not in {"BUY", "SELL"}:
            return LabOperationalDecision(
                model_id=MT5_OPERATIONAL_MODEL_6,
                pair=normalized_pair,
                timeframe=MODEL_6_TIMEFRAME,
                status="NO_CLOSED_CANDLE_SIGNAL",
                ready=False,
                direction="WAIT",
                signal_candle_time=signal_candle_time,
                current_bar_time=current_bar_time,
                risk_reward=MODEL_6_RISK_REWARD,
                atr=atr,
                alpha_id=MODEL_6_ALPHA_ID,
                family="TREND_MOMENTUM",
                source_model="M6_ORIGINAL_MARCO_ZERO",
                reason=str(getattr(analysis, "reason", "Sem sinal M6 no candle fechado.")),
                parameters=parameters,
                diagnostics=diagnostics,
                parity_status="DEMO_BASELINE_APPROVED",
            )
        if entry is None or atr is None or atr <= 0:
            return LabOperationalDecision(
                model_id=MT5_OPERATIONAL_MODEL_6,
                pair=normalized_pair,
                timeframe=MODEL_6_TIMEFRAME,
                status="ENTRY_OR_RISK_INPUT_UNAVAILABLE",
                ready=False,
                direction="WAIT",
                signal_candle_time=signal_candle_time,
                current_bar_time=current_bar_time,
                risk_reward=MODEL_6_RISK_REWARD,
                atr=atr,
                alpha_id=MODEL_6_ALPHA_ID,
                family="TREND_MOMENTUM",
                source_model="M6_ORIGINAL_MARCO_ZERO",
                reason="M6 sem preco vivo ou ATR20 para materializar o risco.",
                parameters=parameters,
                diagnostics=diagnostics,
                parity_status="DEMO_BASELINE_APPROVED",
            )
        minimum_distance = abs(entry) * MODEL_6_MINIMUM_DISTANCE_PERCENT
        distance = max(atr * MODEL_6_ATR_STOP_FACTOR, minimum_distance)
        multiplier = 1.0 if direction == "BUY" else -1.0
        stop = entry - multiplier * distance
        target = entry + multiplier * distance * MODEL_6_RISK_REWARD
        return LabOperationalDecision(
            model_id=MT5_OPERATIONAL_MODEL_6,
            pair=normalized_pair,
            timeframe=MODEL_6_TIMEFRAME,
            status="READY",
            ready=True,
            direction=direction,
            signal_candle_time=signal_candle_time,
            current_bar_time=current_bar_time,
            entry_price=entry,
            stop=stop,
            target=target,
            risk_reward=MODEL_6_RISK_REWARD,
            atr=atr,
            alpha_id=MODEL_6_ALPHA_ID,
            family="TREND_MOMENTUM",
            source_model="M6_ORIGINAL_MARCO_ZERO",
            reason=(
                f"M6 original confirmou {direction} no candle M1 fechado: "
                "media 20/50, momentum 10, volatilidade 20 e RSI14 alinhados."
            ),
            parameters=parameters,
            diagnostics=diagnostics,
            parity_status="DEMO_BASELINE_APPROVED",
        )

    def _mt5_model6_original_plan(
        self,
        row: DashboardMT5ForexSignalRowViewModel,
        fallback_plan: MT5ResearchTradePlan,
        *,
        decision_override: LabOperationalDecision | None = None,
    ) -> tuple[DashboardMT5ForexSignalRowViewModel, MT5ResearchTradePlan]:
        """Materializa o M6 original sem depender do plano M1 ou M5."""
        del fallback_plan
        decision = decision_override or self._mt5_model6_original_decision(
            row.pair, current_price=row.last_price
        )
        if decision_override is None:
            self.lab_operational_decision_cache[
                (MT5_OPERATIONAL_MODEL_6, str(row.pair).upper())
            ] = decision
        parameters = original_trend_momentum_parameters()
        plan = self._mt5_research_trade_plan_for_data(
            symbol=row.pair,
            timeframe=MODEL_6_TIMEFRAME,
            decision=decision.direction,
            active_model="M6_TREND_MOMENTUM_ORIGINAL",
            entry_status="SINAL_TEORICO" if decision.ready else "SEM_GATILHO",
            entry_price=decision.entry_price,
            atr=decision.atr,
            reason=decision.reason,
            lab_parameters=parameters,
            certification_demo_allowed=True,
            certification_score=100.0,
            certification_grade="BASELINE_M6",
            certification_status="DEMO_BASELINE_APPROVED",
            certification_usage="M6 original liberado exclusivamente para MT5 Demo.",
            alpha_id=MODEL_6_ALPHA_ID,
            alpha_version=MODEL_6_ALPHA_VERSION,
            beta_id=MODEL_6_BETA_ID,
            beta_version=MODEL_6_BETA_VERSION,
            beta_mode="FIXED_SL_TP",
        )
        plan = replace(
            plan,
            stop_management=MODEL_6_EXIT_POLICY,
            stop_management_parameters=parameters,
            stop_management_reason=(
                "M6 original aguarda o primeiro toque no SL inicial ou no TP RR2; "
                "o Position Manager nao move SL e nao fecha a posicao."
            ),
            exit_model=MODEL_6_BETA_VERSION,
            beta_id=MODEL_6_BETA_ID,
            beta_version=MODEL_6_BETA_VERSION,
            beta_mode="FIXED_SL_TP",
            beta_reason="Saida fixa original por SL ou TP RR2.",
            source="M6_ORIGINAL_MARCO_ZERO",
            diagnostics=tuple(plan.diagnostics)
            + ("M6_EXIT_CONTRACT=FIXED_SL_TP_RR2",),
        )
        values = decision.parameters
        transformed_row = replace(
            row,
            timeframe=MODEL_6_TIMEFRAME,
            lab_timeframe=MODEL_6_TIMEFRAME,
            last_candle_time=decision.current_bar_time,
            trend=str(values.get("trend") or "INDEFINIDA"),
            momentum=self._optional_float(values.get("momentum")),
            volatility=self._optional_float(values.get("volatility")),
            rsi=self._optional_float(values.get("rsi")),
            short_average=self._optional_float(values.get("short_average")),
            long_average=self._optional_float(values.get("long_average")),
            mid_average=self._optional_float(values.get("mid_average")),
            ema_fast=self._optional_float(values.get("ema_fast")),
            ema_mid=self._optional_float(values.get("ema_mid")),
            ema_slow=self._optional_float(values.get("ema_slow")),
            atr=self._optional_float(values.get("atr")),
            support=self._optional_float(values.get("support")),
            resistance=self._optional_float(values.get("resistance")),
            swing_high=self._optional_float(values.get("swing_high")),
            swing_low=self._optional_float(values.get("swing_low")),
            active_model="M6_TREND_MOMENTUM_ORIGINAL",
            active_model_score=MODEL_6_CONFIDENCE if decision.ready else 0.0,
            active_model_indicators=decision.diagnostics,
            lab_alpha_id=MODEL_6_ALPHA_ID,
            lab_alpha_version=MODEL_6_ALPHA_VERSION,
            beta_id=MODEL_6_BETA_ID,
            beta_version=MODEL_6_BETA_VERSION,
            beta_mode="FIXED_SL_TP",
            beta_reason=(
                "M6 original encerra somente no SL inicial ou no TP RR2."
            ),
            lab_parameters=parameters,
            lab_configuration_source="HISTORICAL_BASELINE_A3BC912",
            decision=decision.direction if decision.ready else "WAIT",
            confidence=MODEL_6_CONFIDENCE if decision.ready else 0.0,
            lab_confidence=MODEL_6_CONFIDENCE,
            lab_ict_score=100.0,
            lab_ict_grade="BASELINE_M6",
            lab_ict_status="DEMO_BASELINE_APPROVED",
            lab_ict_usage="M6 original liberado exclusivamente para MT5 Demo.",
            lab_ict_demo_allowed=True,
            lab_ict_rejection_reasons=(),
            reason=decision.reason,
            theoretical_entry_status=(
                "SINAL_TEORICO" if decision.ready else "SEM_GATILHO"
            ),
            theoretical_entry_candle=decision.signal_candle_time,
            theoretical_entry_price=decision.entry_price,
            theoretical_entry_direction=(
                decision.direction if decision.ready else "WAIT"
            ),
            theoretical_entry_reason=decision.reason,
            entry_filter_status="OK",
            entry_filter_parameter="M6_CONFIGURACAO_ORIGINAL_SEM_FILTRO_NV_V",
            entry_filter_reading=decision.status,
            entry_filter_reason=(
                "O M6 usa somente tendencia, momentum, volatilidade e RSI do "
                "contrato original."
            ),
            research_plan_status=plan.status,
            research_plan_source=plan.source,
            research_plan_entry_price=plan.entry_price,
            research_plan_stop=plan.stop,
            research_plan_target=plan.target,
            research_plan_risk_reward=plan.risk_reward,
            research_plan_stop_multiplier=plan.stop_multiplier,
            research_plan_exit_model=plan.exit_model,
            research_plan_exit_score=plan.exit_score,
            research_plan_exit_candidates=plan.exit_candidates,
            research_plan_risk_pips=plan.risk_pips,
            research_plan_reward_pips=plan.reward_pips,
            research_plan_risk_percent=plan.risk_percent,
            research_plan_reward_percent=plan.reward_percent,
            research_plan_stop_reason=plan.stop_reason,
            research_plan_target_reason=plan.target_reason,
            research_plan_stop_management=plan.stop_management,
            research_plan_stop_management_parameters=dict(
                plan.stop_management_parameters
            ),
            research_plan_stop_management_reason=plan.stop_management_reason,
            dynamic_exit_policy=MODEL_6_EXIT_POLICY,
            dynamic_exit_action="KEEP_ORIGINAL_PLAN",
            dynamic_exit_reason=(
                "M6 aguarda o SL inicial ou o TP RR2, sem gestao dinamica."
            ),
            dynamic_exit_confidence=1.0,
            dynamic_exit_candidate_stop=None,
            dynamic_exit_allowed_to_execute_demo=False,
            dynamic_exit_source="M6_FIXED_SL_TP_RR2",
            research_plan_reason=plan.reason,
            research_plan_invalid_reason=plan.invalid_reason,
            research_plan_invalid_fields=plan.invalid_fields,
            research_plan_next_retry=plan.next_retry,
            research_plan_expected_trigger=plan.expected_trigger,
            research_plan_rr_current=plan.rr_current,
            research_plan_rr_minimum=plan.rr_minimum,
            research_plan_diagnostics=plan.diagnostics + decision.diagnostics,
        )
        return transformed_row, plan

    def _mt5_model7_dynamic_decision(
        self,
        pair: str,
        *,
        current_price: object = None,
        candles_by_market: dict[tuple[str, str], object] | None = None,
    ) -> LabOperationalDecision:
        """Reuse the frozen entry reading while giving M7 its own identity."""
        base = self._mt5_model6_original_decision(
            pair,
            current_price=current_price,
            candles_by_market=candles_by_market,
        )
        return self._mt5_model7_decision_from_base(base)

    def _mt5_model7_decision_from_base(
        self,
        base: LabOperationalDecision,
    ) -> LabOperationalDecision:
        """Clone the shared entry calculation without another MT5/Lab pass."""
        parameters = {
            **dict(base.parameters),
            **model7_trend_momentum_parameters(),
        }
        reason = (
            str(base.reason or "")
            .replace("M6 original", "M7 dinamico")
            .replace("M6 ", "M7 ")
        )
        return replace(
            base,
            model_id=MT5_OPERATIONAL_MODEL_7,
            timeframe=MODEL_7_TIMEFRAME,
            risk_reward=MODEL_7_RISK_REWARD,
            alpha_id=MODEL_7_ALPHA_ID,
            source_model="M7_DYNAMIC_MARCO_ZERO",
            reason=reason,
            parameters=parameters,
            diagnostics=tuple(base.diagnostics)
            + ("M7_EXIT_CONTRACT=DYNAMIC_PROTECT_ONLY_1_50R",),
            parity_status="DEMO_BASELINE_APPROVED",
        )

    def _mt5_model7_dynamic_plan(
        self,
        row: DashboardMT5ForexSignalRowViewModel,
        fallback_plan: MT5ResearchTradePlan,
    ) -> tuple[DashboardMT5ForexSignalRowViewModel, MT5ResearchTradePlan]:
        """Materialize M7 independently with intentional SL protection."""
        pair = str(row.pair).upper()
        decision = self.lab_operational_decision_cache.get(
            (MT5_OPERATIONAL_MODEL_7, pair)
        )
        if decision is None:
            base_decision = self.lab_operational_decision_cache.get(
                (MT5_OPERATIONAL_MODEL_6, pair)
            )
            decision = (
                self._mt5_model7_dynamic_decision(
                    row.pair,
                    current_price=row.last_price,
                )
                if base_decision is None
                else self._mt5_model7_decision_from_base(base_decision)
            )
        self.lab_operational_decision_cache[
            (MT5_OPERATIONAL_MODEL_7, pair)
        ] = decision
        base_row, base_plan = self._mt5_model6_original_plan(
            row,
            fallback_plan,
            decision_override=decision,
        )
        parameters = model7_trend_momentum_parameters()
        plan = replace(
            base_plan,
            stop_management=MODEL_7_EXIT_POLICY,
            stop_management_parameters=parameters,
            stop_management_reason=(
                "M7 preserva o SL inicial ate 1.50R. Depois, o Position Manager "
                "pode proteger por break-even ou ATR trailing, sem FULL_EXIT."
            ),
            alpha_id=MODEL_7_ALPHA_ID,
            alpha_version=MODEL_7_ALPHA_VERSION,
            exit_model=MODEL_7_BETA_VERSION,
            beta_id=MODEL_7_BETA_ID,
            beta_version=MODEL_7_BETA_VERSION,
            beta_mode=MODEL_7_BETA_MODE,
            beta_reason=(
                "Protecao dinamica intencional do M7 por break-even ou ATR "
                "trailing a partir de 1.50R."
            ),
            certification_grade="BASELINE_M7",
            certification_status="DEMO_BASELINE_APPROVED",
            certification_usage=(
                "M7 dinamico liberado exclusivamente para MT5 Demo."
            ),
            source="M7_DYNAMIC_MARCO_ZERO",
            reason=decision.reason,
            diagnostics=tuple(
                item
                for item in base_plan.diagnostics
                if not str(item).startswith("M6_EXIT_CONTRACT=")
            )
            + ("M7_EXIT_CONTRACT=DYNAMIC_PROTECT_ONLY_1_50R",),
        )
        transformed_row = replace(
            base_row,
            active_model="M7_TREND_MOMENTUM_DYNAMIC",
            active_model_score=MODEL_7_CONFIDENCE if decision.ready else 0.0,
            active_model_indicators=decision.diagnostics,
            lab_alpha_id=MODEL_7_ALPHA_ID,
            lab_alpha_version=MODEL_7_ALPHA_VERSION,
            beta_id=MODEL_7_BETA_ID,
            beta_version=MODEL_7_BETA_VERSION,
            beta_mode=MODEL_7_BETA_MODE,
            beta_reason=plan.beta_reason,
            lab_parameters=parameters,
            lab_configuration_source="M7_DYNAMIC_MARCO_ZERO",
            lab_ict_grade="BASELINE_M7",
            lab_ict_status="DEMO_BASELINE_APPROVED",
            lab_ict_usage="M7 dinamico liberado exclusivamente para MT5 Demo.",
            lab_ict_demo_allowed=True,
            lab_ict_rejection_reasons=(),
            reason=decision.reason,
            theoretical_entry_reason=decision.reason,
            entry_filter_parameter="M7_CONFIGURACAO_ORIGINAL_SEM_FILTRO_NV_V",
            entry_filter_reading=decision.status,
            entry_filter_reason=(
                "O M7 usa a entrada Trend Momentum original e uma politica "
                "de protecao pos-entrada independente."
            ),
            research_plan_source=plan.source,
            research_plan_exit_model=plan.exit_model,
            research_plan_stop_management=plan.stop_management,
            research_plan_stop_management_parameters=dict(
                plan.stop_management_parameters
            ),
            research_plan_stop_management_reason=plan.stop_management_reason,
            dynamic_exit_policy=MODEL_7_EXIT_POLICY,
            dynamic_exit_action="HOLD_POSITION",
            dynamic_exit_reason=(
                "M7 aguarda 1.50R antes de autorizar break-even ou ATR trailing."
            ),
            dynamic_exit_confidence=0.55,
            dynamic_exit_candidate_stop=None,
            dynamic_exit_allowed_to_execute_demo=(
                self._dynamic_exit_demo_sl_assisted_enabled()
            ),
            dynamic_exit_source="M7_DYNAMIC_PROTECT_ONLY",
            research_plan_reason=plan.reason,
            research_plan_diagnostics=plan.diagnostics + decision.diagnostics,
        )
        return transformed_row, plan

    def _mt5_model4_inverse_m1_plan(
        self,
        row: DashboardMT5ForexSignalRowViewModel,
        plan: MT5ResearchTradePlan,
    ) -> tuple[DashboardMT5ForexSignalRowViewModel, MT5ResearchTradePlan]:
        transformed_plan = self._mt5_model4_inverse_plan(plan)
        if transformed_plan is None:
            reason = "Modelo 4 aguardando plano M1 valido com entrada, stop e alvo."
            return (
                replace(
                    row,
                    decision="WAIT",
                    theoretical_entry_direction="WAIT",
                    active_model=f"MODELO4_AGUARDA_PLANO_M1 | {row.active_model}",
                    reason=reason,
                    theoretical_entry_reason=reason,
                    research_plan_reason=reason,
                ),
                plan,
            )
        inverse_direction = transformed_plan.direction
        reason = (
            "Modelo 4 espelho do M1: Alpha indicou "
            f"{plan.direction}; operacao invertida para {inverse_direction}. "
            "O stop original do M1 vira alvo; o M4 recebe stop proprio RR1."
        )
        transformed_row = replace(
            row,
            decision=inverse_direction,
            theoretical_entry_direction=inverse_direction,
            active_model=f"MODELO4_ESPELHO_M1 | {row.active_model}",
            reason=reason,
            theoretical_entry_reason=reason,
            beta_id=transformed_plan.beta_id,
            beta_version=transformed_plan.beta_version,
            beta_mode=transformed_plan.beta_mode,
            beta_reason=transformed_plan.beta_reason,
            research_plan_stop=transformed_plan.stop,
            research_plan_target=transformed_plan.target,
            research_plan_risk_reward=transformed_plan.risk_reward,
            research_plan_exit_model=transformed_plan.exit_model,
            research_plan_stop_reason=transformed_plan.stop_reason,
            research_plan_target_reason=transformed_plan.target_reason,
            research_plan_stop_management=transformed_plan.stop_management,
            research_plan_stop_management_parameters=dict(
                transformed_plan.stop_management_parameters
            ),
            research_plan_stop_management_reason=(
                transformed_plan.stop_management_reason
            ),
            research_plan_reason=transformed_plan.reason,
            research_plan_rr_current=transformed_plan.rr_current,
            research_plan_rr_minimum=transformed_plan.rr_minimum,
            research_plan_diagnostics=transformed_plan.diagnostics,
        )
        return transformed_row, transformed_plan

    def _mt5_model4_inverse_plan(
        self,
        plan: MT5ResearchTradePlan,
    ) -> MT5ResearchTradePlan | None:
        direction = str(plan.direction or "WAIT").upper()
        if (
            plan.status != "PLANO_VALIDO"
            or direction not in {"BUY", "SELL"}
            or plan.entry_price is None
            or plan.stop is None
            or plan.target is None
        ):
            return None
        entry = float(plan.entry_price)
        original_stop = float(plan.stop)
        distance = abs(entry - original_stop)
        if distance <= 0:
            return None
        inverse_direction = "SELL" if direction == "BUY" else "BUY"
        inverse_target = original_stop
        inverse_stop = (
            entry + distance
            if inverse_direction == "SELL"
            else entry - distance
        )
        diagnostics = tuple(plan.diagnostics) + (
            f"MODELO4_ESPELHO_M1_ORIGINAL={direction}",
            f"MODELO4_RR_M1_ORIGINAL={float(plan.risk_reward or 0.0):.4f}",
            "MODELO4_TARGET_STOP_ORIGINAL_M1",
            "MODELO4_STOP_PROPRIO_RR1",
        )
        return replace(
            plan,
            direction=inverse_direction,
            stop=inverse_stop,
            target=inverse_target,
            risk_reward=1.0,
            risk_pips=distance,
            reward_pips=distance,
            risk_percent=abs(distance / entry) if entry else 0.0,
            reward_percent=abs(distance / entry) if entry else 0.0,
            stop_reason="Modelo 4: stop proprio RR1, oposto ao alvo espelhado.",
            target_reason="Modelo 4: alvo no stop original do Modelo 1.",
            stop_management="FIXED_STOP_MODELO4_ESPELHO_M1",
            stop_management_parameters={
                "modelo_operacional": MT5_OPERATIONAL_MODEL_4,
                "direcao_m1_original": direction,
                "alvo_modelo4": "STOP_ORIGINAL_M1",
                "stop_modelo4": "DISTANCIA_RR1_PROPRIA",
                "rr_m1_original": f"{float(plan.risk_reward or 0.0):.4f}",
                "rr": "1.0000",
            },
            stop_management_reason=(
                "Modelo 4 adapta somente sua propria perna: inverte a direcao, "
                "usa o stop do M1 como alvo e aplica RR1 proprio."
            ),
            beta_id="BETA004",
            beta_version="BETA004_ESPELHO_M1",
            beta_mode="M1_MIRROR",
            beta_reason=(
                "Modelo 4: espelho operacional do Modelo 1 conforme protocolo "
                "de criacao de modelo."
            ),
            exit_model="BETA004_ESPELHO_M1",
            source="RESEARCH_LAB",
            reason=(
                "Modelo 4 espelho executavel: copia o plano valido do M1, "
                "inverte direcao, usa o stop original como alvo e cria stop "
                "proprio RR1 sem alterar o M1."
            ),
            rr_current=1.0,
            rr_minimum=1.0,
            diagnostics=diagnostics,
        )

    def _mt5_model2_adx_low_present(
        self,
        row: DashboardMT5ForexSignalRowViewModel,
    ) -> bool:
        adx = self._optional_float(getattr(row, "adx", None))
        return adx is not None and adx < 20.0

    def _mt5_model2_adx_wait_reason(
        self,
        row: DashboardMT5ForexSignalRowViewModel,
    ) -> str:
        adx = self._optional_float(getattr(row, "adx", None))
        if adx is None:
            return "Modelo 2 aguardando leitura ADX para validar ADX < 20."
        return f"Modelo 2 aguardando ADX < 20. ADX atual: {adx:.2f}."

    def _mt5_model2_inverse_plan(
        self,
        plan: MT5ResearchTradePlan,
    ) -> MT5ResearchTradePlan | None:
        direction = str(plan.direction or "WAIT").upper()
        if (
            plan.status != "PLANO_VALIDO"
            or direction not in {"BUY", "SELL"}
            or plan.entry_price is None
            or plan.stop is None
        ):
            return None
        entry = float(plan.entry_price)
        original_stop = float(plan.stop)
        distance = abs(entry - original_stop)
        if distance <= 0:
            return None
        inverse_direction = "SELL" if direction == "BUY" else "BUY"
        inverse_target = original_stop
        inverse_stop = (
            entry + distance
            if inverse_direction == "SELL"
            else entry - distance
        )
        risk_percent = abs(distance / entry) if entry else 0.0
        reward_percent = abs(distance / entry) if entry else 0.0
        diagnostics = tuple(plan.diagnostics) + (
            f"MODELO2_ESPELHO_ORIGINAL={direction}",
            "MODELO2_TARGET_STOP_ORIGINAL_RR1",
        )
        return replace(
            plan,
            direction=inverse_direction,
            stop=inverse_stop,
            target=inverse_target,
            risk_reward=1.0,
            risk_pips=distance,
            reward_pips=distance,
            risk_percent=risk_percent,
            reward_percent=reward_percent,
            stop_reason=(
                "Modelo 2: stop em RR1, com a mesma distancia entre entrada e "
                "alvo espelhado."
            ),
            target_reason=(
                "Modelo 2: alvo no stop original da Alpha/Beta2."
            ),
            stop_management="FIXED_STOP_MODELO2_STOP_RR1",
            stop_management_parameters={
                "modelo_operacional": MT5_OPERATIONAL_MODEL_2,
                "direcao_alpha_original": direction,
                "alvo_modelo2": "STOP_ORIGINAL_ALPHA_BETA2",
                "stop_modelo2": "MESMO_TAMANHO_DO_GANHO",
                "rr": "1.0",
            },
            stop_management_reason=(
                "Modelo 2 experimental: sem trailing; entrada espelhada com TP "
                "no stop original da Alpha/Beta2 e stop em RR1."
            ),
            beta_id="BETA002",
            beta_version="BETA002_ESPELHO_STOP_RR1",
            beta_mode="INVERSE_QUICK_TRADE",
            beta_reason=(
                "Teste pratico: inverter sinal da Alpha quando BETA002 historico "
                "indicar sequencia de loss."
            ),
            exit_model="BETA002_ESPELHO_STOP_RR1",
            source="RESEARCH_LAB",
            reason=(
                "Modelo 2 espelho executavel: usa plano valido do Lab, inverte "
                "direcao, usa TP no stop original da Alpha/Beta2 e stop RR1."
            ),
            rr_current=1.0,
            rr_minimum=1.0,
            diagnostics=diagnostics,
        )

    def _mt5_model3_rr3_plan(
        self,
        row: DashboardMT5ForexSignalRowViewModel,
        fallback_plan: MT5ResearchTradePlan,
    ) -> tuple[DashboardMT5ForexSignalRowViewModel, MT5ResearchTradePlan]:
        scenario = self._mt5_model3_rr3_scenario_for_pair(row.pair)
        if scenario is None:
            reason = "M3 aguardando snapshot RR3 aprovado para este par."
            return (
                replace(
                    row,
                    decision="WAIT",
                    theoretical_entry_direction="WAIT",
                    active_model=f"MODELO3_AGUARDA_RR3 | {row.active_model}",
                    reason=reason,
                    theoretical_entry_reason=reason,
                    research_plan_reason=reason,
                ),
                fallback_plan,
            )
        gate_ok, gate_reason = self._mt5_model3_rr3_gate(scenario)
        direction = str(scenario.get("decision", "WAIT") or "WAIT").upper()
        if not gate_ok:
            return (
                replace(
                    row,
                    decision="WAIT",
                    theoretical_entry_direction="WAIT",
                    active_model=f"MODELO3_BLOQUEADO_RR3 | {row.active_model}",
                    reason=gate_reason,
                    theoretical_entry_reason=gate_reason,
                    research_plan_reason=gate_reason,
                ),
                fallback_plan,
            )
        live_direction = str(row.theoretical_entry_direction or row.decision or "WAIT").upper()
        live_entry_status = str(row.theoretical_entry_status or "").upper()
        if live_entry_status != "SINAL_TEORICO" or live_direction != direction:
            reason = (
                "M3 RR3 pronto no snapshot, mas aguardando sinal vivo confirmar "
                f"{direction}. Atual: {live_entry_status or 'SEM_GATILHO'} / {live_direction}."
            )
            return (
                replace(
                    row,
                    decision="WAIT",
                    theoretical_entry_direction="WAIT",
                    active_model=f"MODELO3_AGUARDA_SINAL | {row.active_model}",
                    reason=reason,
                    theoretical_entry_reason=reason,
                    research_plan_reason=reason,
                ),
                fallback_plan,
            )
        parameters = {
            str(key): str(value)
            for key, value in dict(scenario.get("parameters", {}) or {}).items()
        }
        parameters["rr"] = "3.0"
        alpha_id = str(scenario.get("alpha_id") or parameters.get("alpha") or row.lab_alpha_id)
        beta_id = str(scenario.get("beta_id") or parameters.get("beta_id") or row.beta_id)
        beta_version = str(
            scenario.get("beta_version")
            or parameters.get("beta_version")
            or row.beta_version
        )
        beta_mode = str(
            scenario.get("beta_mode")
            or parameters.get("beta_mode")
            or row.beta_mode
        )
        model_name = str(scenario.get("model") or row.active_model)
        reason = (
            f"M3 RR3 executavel: {model_name} {direction}; "
            f"{gate_reason}"
        )
        transformed_row = replace(
            row,
            timeframe=str(scenario.get("timeframe") or row.timeframe),
            lab_timeframe=str(scenario.get("timeframe") or row.lab_timeframe),
            decision=direction,
            theoretical_entry_direction=direction,
            active_model=f"MODELO3_RR3 | {model_name}",
            reason=reason,
            theoretical_entry_reason=reason,
            lab_alpha_id=alpha_id,
            beta_id=beta_id,
            beta_version=beta_version,
            beta_mode=beta_mode,
            beta_reason=str(
                scenario.get("beta_reason")
                or parameters.get("beta_reason")
                or "M3 RR3 usa beta do snapshot experimental aprovado."
            ),
            lab_parameters=parameters,
            lab_confidence=float(scenario.get("lab_confidence") or row.lab_confidence or 0.0),
            active_model_score=float(scenario.get("score") or row.active_model_score or 0.0),
            research_plan_reason=reason,
        )
        transformed_plan = self._mt5_research_trade_plan_for_data(
            symbol=transformed_row.pair,
            timeframe=transformed_row.lab_timeframe or transformed_row.timeframe,
            decision=direction,
            active_model=transformed_row.active_model,
            entry_status=transformed_row.theoretical_entry_status,
            entry_price=transformed_row.theoretical_entry_price,
            atr=transformed_row.atr,
            reason=reason,
            lab_parameters=parameters,
            certification_demo_allowed=True,
            certification_score=float(scenario.get("ict_score") or 100.0),
            certification_grade=str(scenario.get("ict_grade") or "M3"),
            certification_status="M3_RR3_APROVADO",
            certification_usage="M3 RR3 liberado para Demo quando o sinal vivo confirmar.",
            certification_rejection_reasons=(),
            alpha_id=alpha_id,
            alpha_version=str(scenario.get("alpha_version") or row.lab_alpha_version),
            beta_id=beta_id,
            beta_version=beta_version,
            beta_mode=beta_mode,
        )
        return transformed_row, transformed_plan

    def _mt5_model3_rr3_scenario_for_pair(
        self,
        pair: str,
    ) -> dict[str, object] | None:
        payload = self._load_mt5_model3_rr3_snapshot()
        source = list(payload.get("scenario_ranking", []) or [])
        if not source:
            source = list(payload.get("best_scenarios_by_market", []) or [])
        scenarios = [
            item
            for item in source
            if isinstance(item, dict)
            and str(item.get("pair", "") or "").upper() == str(pair or "").upper()
            and self._mt5_model3_rr3_matches(item)
        ]
        if not scenarios:
            return None
        return max(
            scenarios,
            key=self._mt5_model3_rr3_runtime_rank,
        )

    def _load_mt5_model3_rr3_snapshot(self) -> dict[str, object]:
        path = self._mt5_research_experimental_snapshot_path("rr3")
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return {}
        return payload if isinstance(payload, dict) else {}

    def _mt5_model3_rr3_matches(self, scenario: dict[str, object]) -> bool:
        parameters = dict(scenario.get("parameters", {}) or {})
        return self._optional_float(parameters.get("rr")) == 3.0

    def _mt5_model3_rr3_runtime_rank(
        self,
        scenario: dict[str, object],
    ) -> tuple[bool, bool, bool, float, int, float, float]:
        status_ok = str(scenario.get("status", "") or "").upper() == "APROVADO"
        sample = int(self._optional_float(scenario.get("lab_confidence_sample_size")) or 0)
        profit_factor = self._optional_float(
            scenario.get("lab_confidence_profit_factor")
        ) or 0.0
        confidence = self._optional_float(scenario.get("lab_confidence")) or 0.0
        score = self._optional_float(scenario.get("score")) or 0.0
        return (
            status_ok,
            status_ok,
            sample > 0,
            confidence,
            sample,
            profit_factor,
            score,
        )

    def _mt5_model3_rr3_gate(
        self,
        scenario: dict[str, object],
    ) -> tuple[bool, str]:
        parameters = dict(scenario.get("parameters", {}) or {})
        rr = self._optional_float(parameters.get("rr"))
        if rr != 3.0:
            return False, f"M3 bloqueado: RR do cenario={rr or 'N/D'}, esperado 3.0."
        status = str(scenario.get("status", "") or "").upper()
        if status != "APROVADO":
            return False, f"M3 bloqueado: status RR3 {status or 'N/D'}."
        sample = int(self._optional_float(scenario.get("lab_confidence_sample_size")) or 0)
        profit_factor = self._optional_float(
            scenario.get("lab_confidence_profit_factor")
        ) or 0.0
        confidence = self._optional_float(scenario.get("lab_confidence")) or 0.0
        score = self._optional_float(scenario.get("score")) or 0.0
        return True, (
            "M3 RR3 vencedor aprovado; "
            f"amostra={sample}, PF={profit_factor:.2f}, "
            f"confirmacao={confidence:.2%}, score={score:.2f}."
        )

    def _mt5_demo_execution_enabled(self) -> bool:
        from core.mt5_execution_account import MT5ExecutionAccount

        return MT5ExecutionAccount.from_env().configured

    def _enable_mt5_demo_provider(self) -> None:
        from core.mt5_execution_account import MT5ExecutionAccount

        current_provider = getattr(self.demo_robot_execution_service, "provider", None)
        if (
            current_provider.__class__.__name__ == "MT5DemoExecutionProvider"
            and getattr(current_provider, "execution_account", None) == MT5ExecutionAccount.from_env()
        ):
            current_provider.operational_model_state_path = (
                Path(".traderia") / "mt5_operational_model.json"
            )
            object.__setattr__(
                self,
                "demo_robot_execution_service",
                DemoExecutionService(
                    provider=current_provider,
                    policy=self._mt5_demo_execution_policy_from_env(),
                    daily_operations=self.demo_robot_execution_service.daily_operations,
                    daily_result=self.demo_robot_execution_service.daily_result,
                    audit_log=self.demo_robot_execution_service.audit_log,
                ),
            )
            return
        provider_module = importlib.import_module(
            "infrastructure.execution.mt5_demo_execution_provider"
        )
        provider_class = getattr(provider_module, "MT5DemoExecutionProvider")
        object.__setattr__(
            self,
            "demo_robot_execution_service",
            DemoExecutionService(
                provider=provider_class(
                    operational_model_state_path=(
                        Path(".traderia") / "mt5_operational_model.json"
                    )
                ),
                policy=self._mt5_demo_execution_policy_from_env(),
            ),
        )

    def _mt5_demo_execution_policy_from_env(self) -> DemoExecutionPolicy:
        return DemoExecutionPolicy(
            max_daily_operations=int(os.environ.get("TRADERIA_DEMO_MAX_TRADES", "0")),
            max_daily_loss=float(os.environ.get("TRADERIA_DEMO_MAX_DAILY_LOSS", "0")),
            allowed_start=os.environ.get(
                "TRADERIA_DEMO_ALLOWED_START",
                "00:00",
            ),
            allowed_end=os.environ.get("TRADERIA_DEMO_ALLOWED_END", "23:59"),
        )

    def _demo_robot_view_model(
        self,
        row: DashboardMT5ForexSignalRowViewModel,
        status: str,
        message: str,
        result_status: str,
        result_message: str,
        entry_price: float | None = None,
        stop: float | None = None,
        target: float | None = None,
        provider: str = "MT5_DEMO_DISABLED",
        mt5_order_send_enabled: bool = False,
        rejection_tree: list[DashboardDemoRobotRejectionStepViewModel] | None = None,
    ) -> DashboardDemoRobotViewModel:
        return DashboardDemoRobotViewModel(
            status=status,
            message=message,
            selected_pair=row.pair,
            timeframe=row.timeframe,
            model=row.active_model,
            decision=row.decision,
            entry_price=entry_price
            if entry_price is not None
            else row.last_price
            if row.decision in {"BUY", "SELL"}
            and status in {"EXECUTED", "REJECTED"}
            else None,
            stop=stop,
            target=target,
            result_status=result_status,
            result_message=result_message,
            provider=provider,
            real_order_enabled=(
                os.environ.get("TRADERIA_EXECUTION_ACCOUNT_MODE", "DEMO").upper() == "REAL"
                and self._mt5_demo_execution_enabled()
                and mt5_order_send_enabled
            ),
            mt5_order_send_enabled=mt5_order_send_enabled,
            lab_configuration=self.mt5_visual_signal_exporter._lab_configuration(row),
            market_indicators=self.mt5_visual_signal_exporter._market_indicators(row),
            active_indicators=tuple(row.active_model_indicators),
            rejection_tree=rejection_tree or [],
            audit_log=self._demo_robot_audit_rows(),
        )

    def _demo_robot_rejection_tree(
        self,
        row: DashboardMT5ForexSignalRowViewModel,
        plan: MT5ResearchTradePlan | None,
        *,
        enabled: bool,
        mt5_order_send_enabled: bool,
        time_context: object | None = None,
        result_status: str = "",
        result_message: str = "",
    ) -> list[DashboardDemoRobotRejectionStepViewModel]:
        steps: list[DashboardDemoRobotRejectionStepViewModel] = []

        def add(stage: str, passed: bool, reason: str, detail: str = "") -> None:
            steps.append(
                DashboardDemoRobotRejectionStepViewModel(
                    order=len(steps) + 1,
                    symbol=row.pair,
                    timeframe=row.timeframe,
                    stage=stage,
                    status="APROVADO" if passed else "BLOQUEADO",
                    reason=reason,
                    detail=detail,
                )
            )

        add(
            "Kill switch demo",
            enabled,
            "Robo demo armado." if enabled else "Robo demo desarmado.",
        )
        add(
            "Envio MT5 Demo habilitado",
            mt5_order_send_enabled,
            (
                "TRADERIA_DEMO_EXECUTION_ENABLED=1."
                if mt5_order_send_enabled
                else "Variavel TRADERIA_DEMO_EXECUTION_ENABLED nao habilitada."
            ),
        )
        has_research = row.lab_configuration_source == "RESEARCH_LAB"
        add(
            "Research Constants",
            has_research,
            (
                "Configuracao veio do Research Lab."
                if has_research
                else "Sem constantes certificadas do Research Lab."
            ),
            str(row.lab_configuration_source),
        )
        add(
            "ICT informativo",
            True,
            (
                f"ICT {row.lab_ict_score:.2f} classe {row.lab_ict_grade} registrado."
                if row.lab_ict_demo_allowed
                else f"ICT {row.lab_ict_score:.2f} classe {row.lab_ict_grade} nao bloqueia Demo."
            ),
            " | ".join(row.lab_ict_rejection_reasons) or row.lab_ict_status,
        )
        signal_ok = row.decision in {"BUY", "SELL"}
        add(
            "Sinal direcional",
            signal_ok,
            (
                f"Decisao {row.decision}."
                if signal_ok
                else "Decisao WAIT; sem BUY/SELL."
            ),
        )
        entry_ok = row.theoretical_entry_status == "SINAL_TEORICO"
        add(
            "Zona de interesse",
            entry_ok,
            (
                "Entrada autorizada na zona de interesse."
                if entry_ok
                else row.theoretical_entry_status
            ),
            row.theoretical_entry_reason,
        )
        plan_ok = plan is not None and plan.status == "PLANO_VALIDO"
        add(
            "Trade Plan",
            plan_ok,
            (
                "Plano do Research Lab esta PLANO_VALIDO."
                if plan_ok
                else f"Plano bloqueado: {getattr(plan, 'status', 'SEM_PLANO')}."
            ),
            getattr(plan, "reason", "") if plan is not None else "",
        )
        if time_context is not None:
            temporal_blocked = bool(getattr(time_context, "temporal_blocked", False))
            add(
                "Tempo",
                not temporal_blocked,
                (
                    "Sem bloqueio temporal."
                    if not temporal_blocked
                    else str(getattr(time_context, "temporal_status", "BLOQUEADO"))
                ),
                str(getattr(time_context, "temporal_reason", "")),
            )
        else:
            add("Tempo", True, "Nao avaliado ainda; depende de plano valido.")
        add(
            "Evento macro",
            True,
            "Calendario macroeconomico nao configurado; sem bloqueio ativo.",
        )
        entry_filter_ok = str(row.entry_filter_status).upper() == "OK"
        add(
            "Filtro entrada NV-V",
            entry_filter_ok,
            (
                "Filtro robusto ausente ou aprovado."
                if entry_filter_ok
                else row.entry_filter_status
            ),
            f"{row.entry_filter_parameter} | {row.entry_filter_reason}",
        )
        if result_status:
            add(
                "Decision/Risk/Execution",
                result_status in {"EXECUTED", "ACCEPTED"},
                result_status,
                result_message,
            )
        return steps

    def _demo_robot_audit_rows(self) -> list[DashboardDemoRobotAuditViewModel]:
        return [
            DashboardDemoRobotAuditViewModel(
                timestamp=format_dashboard_timestamp(row.timestamp),
                symbol=row.symbol,
                side=row.side,
                quantity=row.quantity,
                accepted=row.accepted,
                status=row.status,
                message=row.message,
                ticket=row.ticket,
                alpha_id=row.alpha_id,
                alpha_version=row.alpha_version,
                beta_id=row.beta_id,
                beta_version=row.beta_version,
                beta_mode=row.beta_mode,
                technical_score=row.technical_score,
                historical_confirmation=row.historical_confirmation,
                entry_price=row.entry_price,
                stop=row.stop,
                target=row.target,
                risk_reward=row.risk_reward,
                candle_time=row.candle_time,
                mt5_position=row.mt5_position,
            )
            for row in self.demo_robot_execution_service.list_audit_log()
        ]

    def get_timeframe_optimization_results(
        self,
    ) -> list[TimeframeOptimizationResult]:
        """Retorna ranking de timeframes pela fachada do dashboard."""
        return self.mt5_market_data_service.get_timeframe_optimization_results()

    def load_timeframe_optimization_results(
        self,
        count: int | None = None,
    ) -> list[TimeframeOptimizationResult]:
        """Executa Timeframe Optimizer em modo pesquisa read-only."""
        return self.mt5_market_data_service.load_timeframe_optimization_results(
            count=count,
        )

    def get_live_research_data(self) -> LiveResearchDashboardData:
        """Retorna ultimo estado live read-only pela fachada do dashboard."""
        return self._to_live_research_dashboard_data(
            self.live_research_service.get_latest_data()
        )

    def list_live_research_history(self) -> list[LiveResearchHistoryRow]:
        """Lista historico live read-only pela fachada do dashboard."""
        return self._to_live_research_history_rows(
            self.live_research_service.list_snapshot_history()
        )

    def get_live_research_session_summary(
        self,
    ) -> LiveResearchSessionSummaryData:
        """Retorna resumo estatistico live read-only pela fachada."""
        return self._to_live_research_session_summary_data(
            self.live_research_service.get_session_summary()
        )

    def list_live_research_signal_quality(
        self,
    ) -> list[LiveResearchSignalQualityRow]:
        """Lista qualidade dos sinais live pela fachada do dashboard."""
        return self._to_live_research_signal_quality_rows(
            self.live_research_service.list_signal_quality()
        )

    def list_live_experiment_signals(self) -> list[LiveExperimentSignalData]:
        """Lista sinais do experimento live via Research Lab."""
        return self.research_lab_service.list_live_experiment_signals()

    def get_live_experiment_summary(self) -> LiveExperimentSummaryData:
        """Retorna resumo do experimento live via Research Lab."""
        return self.research_lab_service.live_experiment_summary()

    def _to_view_model_system_status(
        self,
        data: DashboardData,
    ) -> DashboardSystemStatusViewModel:
        status = data.system_status
        return DashboardSystemStatusViewModel(
            status=str(getattr(status, "status", "N/D")),
            active_symbol=str(getattr(status, "active_symbol", "N/D")),
            version=str(getattr(status, "version", "N/D")),
            event_count=int(getattr(status, "event_count", 0) or 0),
            loaded_strategies_count=int(
                getattr(status, "loaded_strategies_count", 0) or 0
            ),
        )

    def _to_view_model_replay_status(
        self,
        data: DashboardData,
    ) -> DashboardReplayStatusViewModel:
        replay = data.replay_data
        signal = getattr(replay, "strategy_signal", None)
        return DashboardReplayStatusViewModel(
            status=str(getattr(replay, "status", "N/D")),
            total_candles=int(getattr(replay, "total_candles", 0) or 0),
            current_index=int(getattr(replay, "current_index", -1) or -1),
            active_strategy_name=str(
                getattr(replay, "active_strategy_name", "N/D")
            ),
            active_strategy_label=str(
                getattr(replay, "active_strategy_label", "N/D")
            ),
            last_decision=str(getattr(signal, "decision", "N/D")),
            is_running=bool(getattr(replay, "is_running", False)),
        )

    def _to_view_model_live_status(
        self,
        data: DashboardData,
    ) -> DashboardLiveResearchStatusViewModel:
        live = data.live_research_data
        return DashboardLiveResearchStatusViewModel(
            symbol=live.symbol,
            timeframe=live.timeframe,
            candles_ingested=live.candles_ingested,
            strategies_evaluated=live.strategies_evaluated,
            strategy_signals=live.strategy_signals,
            decision_contexts=live.decision_contexts,
            last_decision=live.last_decision,
            last_confidence=live.last_confidence,
            read_only=live.safety_status == "READ ONLY",
            has_data=live.has_data,
        )

    def _to_view_model_live_summary(
        self,
        data: DashboardData,
    ) -> DashboardLiveSessionSummaryViewModel:
        summary = data.live_research_data.session_summary
        return DashboardLiveSessionSummaryViewModel(
            total_snapshots=summary.total_snapshots,
            buy_count=summary.buy_count,
            sell_count=summary.sell_count,
            wait_count=summary.wait_count,
            average_confidence=summary.average_confidence,
            highest_confidence=summary.highest_confidence,
            lowest_confidence=summary.lowest_confidence,
            last_decision=summary.last_decision,
            last_timestamp=summary.last_timestamp,
        )

    def _to_view_model_signal_quality(
        self,
        data: DashboardData,
    ) -> list[DashboardLiveSignalQualityViewModel]:
        return [
            DashboardLiveSignalQualityViewModel(
                strategy_name=row.strategy_name,
                signal_count=row.signal_count,
                buy_count=row.buy_count,
                sell_count=row.sell_count,
                wait_count=row.wait_count,
                average_confidence=row.average_confidence,
                last_decision=row.last_decision,
            )
            for row in data.live_research_data.signal_quality
        ]

    def _to_view_model_live_history(
        self,
        data: DashboardData,
    ) -> list[DashboardLiveHistoryViewModel]:
        return [
            DashboardLiveHistoryViewModel(
                timestamp=row.timestamp,
                symbol=row.symbol,
                timeframe=row.timeframe,
                decision=row.decision,
                confidence=row.confidence,
                strategy_signals=row.strategy_signals,
                decision_contexts=row.decision_contexts,
            )
            for row in data.live_research_data.history
        ]

    def _to_view_model_research_status(
        self,
        data: DashboardData,
    ) -> DashboardResearchStatusViewModel:
        last = data.last_research_experiment
        return DashboardResearchStatusViewModel(
            experiments_count=len(data.research_lab_experiments),
            benchmarks_count=len(data.research_benchmarks),
            validations_count=len(data.benchmark_validations),
            last_experiment_name=str(
                getattr(last, "experiment_name", "N/D")
                if last is not None
                else "N/D"
            ),
            live_signals_count=data.live_experiment_summary.total_signals,
        )

    def _to_view_model_safety_status(
        self,
        data: DashboardData,
    ) -> DashboardSafetyStatusViewModel:
        alpha_status = data.alpha001_status
        return DashboardSafetyStatusViewModel(
            status="READ ONLY",
            read_only=True,
            real_trading_authorized=bool(
                getattr(alpha_status, "real_trading_authorized", False)
            ),
            broker_integrated=bool(
                getattr(alpha_status, "broker_mt5_integrated", False)
            ),
            order_execution_enabled=False,
        )

    def _to_view_model_mt5_market_data(
        self,
        data: DashboardData,
    ) -> DashboardMT5MarketDataViewModel:
        mt5_data = data.mt5_market_data
        return DashboardMT5MarketDataViewModel(
            connection_status=mt5_data.connection_status,
            server=mt5_data.server,
            account=mt5_data.account,
            account_type=mt5_data.account_type,
            available_symbols=list(mt5_data.available_symbols),
            supported_symbols=list(mt5_data.supported_symbols),
            selected_symbol=mt5_data.selected_symbol,
            supported_timeframes=list(mt5_data.supported_timeframes),
            selected_timeframe=mt5_data.selected_timeframe,
            candles_loaded=mt5_data.candles_loaded,
            last_candle=self._to_view_model_mt5_candle(mt5_data.last_candle),
            candles=[
                self._to_view_model_mt5_candle(candle)
                for candle in mt5_data.candles
                if self._to_view_model_mt5_candle(candle) is not None
            ],
            message=mt5_data.message,
            read_only_status=mt5_data.read_only_status,
            real_operation_authorized=mt5_data.real_operation_authorized,
        )

    def _to_view_model_mt5_candle(
        self,
        candle: object | None,
    ) -> DashboardMT5CandleViewModel | None:
        if candle is None:
            return None
        return DashboardMT5CandleViewModel(
            timestamp=format_dashboard_timestamp(getattr(candle, "timestamp", "N/D")),
            open=float(getattr(candle, "open", 0.0)),
            high=float(getattr(candle, "high", 0.0)),
            low=float(getattr(candle, "low", 0.0)),
            close=float(getattr(candle, "close", 0.0)),
            volume=int(getattr(candle, "volume", 0) or 0),
        )

    def _to_view_model_mt5_forex_signals(
        self,
        data: DashboardData,
        research: DashboardMT5HeuristicResearchViewModel | None = None,
    ) -> DashboardMT5ForexSignalViewModel:
        forex = (
            data.mt5_forex_signals
            if hasattr(data, "mt5_forex_signals")
            else data
        )
        active_models = self._active_mt5_research_models_by_market(research)
        active_research_rows = self._active_mt5_research_rows_by_market(research)
        return DashboardMT5ForexSignalViewModel(
            connection_status=forex.connection_status,
            server=forex.server,
            account=forex.account,
            account_type=forex.account_type,
            timeframe=forex.timeframe,
            pairs=[
                self._to_view_model_mt5_forex_signal_row(
                    row,
                    self._active_mt5_research_model_for_row(
                        row,
                        active_models,
                        research,
                    ),
                    self._active_mt5_research_row_for_source_row(
                        row,
                        active_research_rows,
                    ),
                )
                for row in forex.pairs
            ],
            available_pairs=list(forex.available_pairs),
            unavailable_pairs=list(forex.unavailable_pairs),
            message=forex.message,
            read_only_status=forex.read_only_status,
            real_operation_authorized=forex.real_operation_authorized,
            connection_health=forex.connection_health,
            connection_health_icon=forex.connection_health_icon,
            last_update=format_dashboard_timestamp(forex.last_update),
            last_mt5_read=format_dashboard_timestamp(forex.last_mt5_read),
            last_candle_time=format_dashboard_timestamp(forex.last_candle_time),
            refresh_id=forex.refresh_id,
            seconds_since_update=forex.seconds_since_update,
            health_message=forex.health_message,
            last_research_update=forex.last_research_update,
            research_cache_status=forex.research_cache_status,
            fast_refresh_duration_ms=forex.fast_refresh_duration_ms,
            research_refresh_duration_ms=forex.research_refresh_duration_ms,
            latency_breakdown=dict(forex.latency_breakdown),
            connection_diagnostic=self._to_view_model_mt5_connection_diagnostic(
                forex.connection_diagnostic
            ),
            mt5_safe_mode=bool(getattr(forex, "mt5_safe_mode", True)),
            safe_mode_message=str(getattr(forex, "safe_mode_message", "")),
            safe_mode_source=str(
                getattr(forex, "safe_mode_source", "MT5_SAFE_MODE")
            ),
            safe_mode_status=str(getattr(forex, "safe_mode_status", "OFFLINE")),
            safe_mode_received_candles=int(
                getattr(forex, "safe_mode_received_candles", 0) or 0
            ),
            safe_mode_last_price=getattr(forex, "safe_mode_last_price", None),
            safe_mode_error=str(getattr(forex, "safe_mode_error", "")),
        )

    def _to_view_model_mt5_forex_signal_row(
        self,
        row: object,
        active_model: str,
        active_research_row: object | None = None,
    ) -> DashboardMT5ForexSignalRowViewModel:
        lab_parameters = self._lab_parameters_from_research_row(active_research_row)
        lab_ict_score = float(getattr(active_research_row, "ict_score", 0.0) or 0.0)
        lab_ict_grade = str(getattr(active_research_row, "ict_grade", "E") or "E")
        lab_ict_status = str(
            getattr(active_research_row, "ict_status", "REJEITADA") or "REJEITADA"
        )
        lab_ict_usage = str(
            getattr(active_research_row, "ict_usage", "Rejeitada.") or "Rejeitada."
        )
        lab_ict_demo_allowed = bool(
            getattr(active_research_row, "ict_demo_allowed", False)
        )
        lab_ict_rejection_reasons = tuple(
            getattr(active_research_row, "ict_rejection_reasons", ()) or ()
        )
        lab_timeframe = str(
            getattr(
                active_research_row,
                "ideal_timeframe",
                getattr(active_research_row, "timeframe", getattr(row, "timeframe", "M1")),
            )
            or getattr(row, "timeframe", "M1")
        )
        execution_timeframe = lab_timeframe or str(getattr(row, "timeframe", "M1"))
        analysis_row = self._latest_mt5_forex_row_for_timeframe(
            row,
            execution_timeframe,
            allow_fetch_missing=active_research_row is not None,
        )
        candidate = self._active_model_candidate(
            analysis_row,
            active_model,
            lab_parameters,
        )
        decision = str(candidate["decision"])
        confidence = float(candidate["score"])
        reason = f"{active_model}: {candidate['reason']}"
        theoretical_entry = self._theoretical_entry_for_row(
            analysis_row,
            active_model,
            lab_parameters,
            candidate,
        )
        entry_filter = self._entry_filter_for_view_row(
            analysis_row,
            active_research_row,
            theoretical_entry,
        )
        research_plan = self._mt5_research_trade_plan_for_data(
            symbol=str(getattr(row, "pair", "N/D")),
            timeframe=execution_timeframe,
            decision=decision,
            active_model=active_model,
            entry_status=str(theoretical_entry["status"]),
            entry_price=theoretical_entry["price"],
            atr=getattr(analysis_row, "atr", None),
            reason=reason,
            lab_parameters=lab_parameters,
            certification_demo_allowed=lab_ict_demo_allowed,
            certification_score=lab_ict_score,
            certification_grade=lab_ict_grade,
            certification_status=lab_ict_status,
            certification_usage=lab_ict_usage,
            certification_rejection_reasons=lab_ict_rejection_reasons,
        )
        beta_id = research_plan.beta_id
        beta_version = research_plan.beta_version
        beta_mode = research_plan.beta_mode
        beta_reason = research_plan.beta_reason
        dynamic_exit_reading = self._mt5_dynamic_exit_reading(
            analysis_row,
            research_plan,
        )
        dynamic_exit = self._mt5_dynamic_exit_recommendation(
            dynamic_exit_reading,
            research_plan,
        )
        dynamic_exit_simulation = self._mt5_dynamic_exit_simulation_decision(
            dynamic_exit_reading,
            dynamic_exit,
            research_plan,
            analysis_row,
        )
        return DashboardMT5ForexSignalRowViewModel(
            pair=row.pair,
            status=analysis_row.status,
            last_price=analysis_row.last_price,
            last_candle_time=format_dashboard_timestamp(analysis_row.last_candle_time),
            trend=analysis_row.trend,
            momentum=analysis_row.momentum,
            volatility=analysis_row.volatility,
            rsi=analysis_row.rsi,
            short_average=analysis_row.short_average,
            long_average=analysis_row.long_average,
            active_model=active_model,
            active_model_score=confidence,
            active_model_indicators=self._active_model_indicators(
                analysis_row,
                active_model,
                lab_parameters,
            ),
            lab_alpha_id=str(lab_parameters.get("alpha", "ALPHA001")),
            lab_alpha_version=str(lab_parameters.get("alpha_version", "v1")),
            beta_id=beta_id,
            beta_version=beta_version,
            beta_mode=beta_mode,
            beta_reason=beta_reason,
            lab_timeframe=lab_timeframe,
            lab_parameters=lab_parameters,
            lab_configuration_source=(
                "RESEARCH_LAB"
                if active_research_row is not None and lab_parameters
                else "DEFAULT"
            ),
            decision=decision,
            confidence=confidence,
            lab_confidence=float(getattr(active_research_row, "confidence", 0.0) or 0.0),
            lab_ict_score=lab_ict_score,
            lab_ict_grade=lab_ict_grade,
            lab_ict_status=lab_ict_status,
            lab_ict_usage=lab_ict_usage,
            lab_ict_demo_allowed=lab_ict_demo_allowed,
            lab_ict_rejection_reasons=lab_ict_rejection_reasons,
            reason=reason,
            mid_average=getattr(analysis_row, "mid_average", None),
            ema_fast=getattr(analysis_row, "ema_fast", None),
            ema_mid=getattr(analysis_row, "ema_mid", None),
            ema_slow=getattr(analysis_row, "ema_slow", None),
            adx=getattr(analysis_row, "adx", None),
            macd=getattr(analysis_row, "macd", None),
            macd_signal=getattr(analysis_row, "macd_signal", None),
            atr=getattr(analysis_row, "atr", None),
            atr_average=getattr(analysis_row, "atr_average", None),
            bollinger_upper=getattr(analysis_row, "bollinger_upper", None),
            bollinger_lower=getattr(analysis_row, "bollinger_lower", None),
            tick_volume=getattr(analysis_row, "tick_volume", None),
            tick_volume_average=getattr(analysis_row, "tick_volume_average", None),
            day_high=getattr(analysis_row, "day_high", None),
            day_low=getattr(analysis_row, "day_low", None),
            donchian_high=getattr(analysis_row, "donchian_high", None),
            donchian_low=getattr(analysis_row, "donchian_low", None),
            pivot=getattr(analysis_row, "pivot", None),
            vwap=getattr(analysis_row, "vwap", None),
            z_score=getattr(analysis_row, "z_score", None),
            support=getattr(analysis_row, "support", None),
            resistance=getattr(analysis_row, "resistance", None),
            swing_high=getattr(analysis_row, "swing_high", None),
            swing_low=getattr(analysis_row, "swing_low", None),
            spread=getattr(analysis_row, "spread", None),
            spread_average=getattr(analysis_row, "spread_average", None),
            slippage_estimate=getattr(analysis_row, "slippage_estimate", None),
            price_speed=getattr(analysis_row, "price_speed", None),
            candles_loaded=analysis_row.candles_loaded,
            sample_size=analysis_row.sample_size,
            win_rate=analysis_row.win_rate,
            avg_return=analysis_row.avg_return,
            profit_factor=analysis_row.profit_factor,
            max_drawdown=analysis_row.max_drawdown,
            matched_context_count=analysis_row.matched_context_count,
            rejected_reason=analysis_row.rejected_reason,
            volatility_bucket=analysis_row.volatility_bucket,
            rsi_bucket=analysis_row.rsi_bucket,
            momentum_sign=analysis_row.momentum_sign,
            ma_distance_bucket=analysis_row.ma_distance_bucket,
            confidence_penalties=tuple(analysis_row.confidence_penalties),
            confidence_drivers=tuple(analysis_row.confidence_drivers),
            timeframe=analysis_row.timeframe,
            configured_candles=analysis_row.configured_candles,
            requested_candles=analysis_row.requested_candles,
            received_candles=analysis_row.received_candles,
            research_candles_used=analysis_row.research_candles_used,
            last_update=format_dashboard_timestamp(analysis_row.last_update),
            diagnostics_status=analysis_row.diagnostics_status,
            diagnostics_log=analysis_row.diagnostics_log,
            theoretical_entry_status=theoretical_entry["status"],
            theoretical_entry_candle=format_dashboard_timestamp(
                theoretical_entry["candle"]
            ),
            theoretical_entry_price=theoretical_entry["price"],
            theoretical_entry_direction=theoretical_entry["direction"],
            theoretical_entry_reason=theoretical_entry["reason"],
            entry_filter_status=str(entry_filter["status"]),
            entry_filter_parameter=str(entry_filter["parameter"]),
            entry_filter_reading=str(entry_filter["reading"]),
            entry_filter_reason=str(entry_filter["reason"]),
            research_plan_status=research_plan.status,
            research_plan_source=research_plan.source,
            research_plan_entry_price=research_plan.entry_price,
            research_plan_stop=research_plan.stop,
            research_plan_target=research_plan.target,
            research_plan_risk_reward=research_plan.risk_reward,
            research_plan_stop_multiplier=research_plan.stop_multiplier,
            research_plan_exit_model=research_plan.exit_model,
            research_plan_exit_score=research_plan.exit_score,
            research_plan_exit_candidates=research_plan.exit_candidates,
            research_plan_risk_pips=research_plan.risk_pips,
            research_plan_reward_pips=research_plan.reward_pips,
            research_plan_risk_percent=research_plan.risk_percent,
            research_plan_reward_percent=research_plan.reward_percent,
            research_plan_stop_reason=research_plan.stop_reason,
            research_plan_target_reason=research_plan.target_reason,
            research_plan_stop_management=research_plan.stop_management,
            research_plan_stop_management_parameters=dict(
                research_plan.stop_management_parameters
            ),
            research_plan_stop_management_reason=research_plan.stop_management_reason,
            dynamic_exit_policy=dynamic_exit.policy,
            dynamic_exit_action=dynamic_exit.action,
            dynamic_exit_reason=dynamic_exit.reason,
            dynamic_exit_confidence=dynamic_exit.confidence,
            dynamic_exit_market_state=dynamic_exit.market_state,
            dynamic_exit_r_multiple=dynamic_exit.r_multiple,
            dynamic_exit_candidate_stop=dynamic_exit.candidate_stop,
            dynamic_exit_allowed_to_execute_demo=(
                dynamic_exit.allowed_to_execute_demo
            ),
            dynamic_exit_source=dynamic_exit.source,
            dynamic_exit_simulation_enabled=self._dynamic_exit_simulation_enabled(),
            dynamic_exit_simulation_allowed=(
                dynamic_exit_simulation.allowed_to_simulate
            ),
            dynamic_exit_simulation_current_stop=(
                dynamic_exit_simulation.current_stop
            ),
            dynamic_exit_simulation_candidate_stop=(
                dynamic_exit_simulation.candidate_stop
            ),
            dynamic_exit_simulation_approved_stop=(
                dynamic_exit_simulation.approved_stop
            ),
            dynamic_exit_simulation_rejection_reasons=(
                dynamic_exit_simulation.rejection_reasons
            ),
            dynamic_exit_simulation_created_at=(
                dynamic_exit_simulation.created_at
            ),
            dynamic_exit_demo_sl_assisted_enabled=(
                self._dynamic_exit_demo_sl_assisted_enabled()
            ),
            dynamic_exit_demo_sl_assisted_gate=(
                "APROVADO"
                if (
                    self._dynamic_exit_demo_sl_assisted_enabled()
                    and dynamic_exit_simulation.allowed_to_simulate
                    and bool(self.mt5_demo_robot_service.enabled)
                    and dynamic_exit_simulation.ticket is not None
                )
                else "REJEITADO"
            ),
            dynamic_exit_demo_sl_assisted_message=(
                "DEMO ASSISTIDO pronto para confirmacao manual."
                if (
                    self._dynamic_exit_demo_sl_assisted_enabled()
                    and dynamic_exit_simulation.allowed_to_simulate
                    and bool(self.mt5_demo_robot_service.enabled)
                    and dynamic_exit_simulation.ticket is not None
                )
                else "Execucao assistida desligada ou sem gate/ticket aprovado."
            ),
            research_plan_reason=research_plan.reason,
            research_plan_invalid_reason=research_plan.invalid_reason,
            research_plan_invalid_fields=research_plan.invalid_fields,
            research_plan_next_retry=research_plan.next_retry,
            research_plan_expected_trigger=research_plan.expected_trigger,
            research_plan_rr_current=research_plan.rr_current,
            research_plan_rr_minimum=research_plan.rr_minimum,
            research_plan_diagnostics=research_plan.diagnostics,
        )

    def _entry_filter_for_view_row(
        self,
        row: object,
        active_research_row: object | None,
        theoretical_entry: dict[str, object],
    ) -> dict[str, str]:
        """Gate operacional: usa somente filtros NV-V robustos e avaliaveis online."""
        rules = self._entry_filter_rules_from_research_row(active_research_row)
        if not rules:
            return {
                "status": "OK",
                "parameter": "SEM_FILTRO_ROBUSTO",
                "reading": "N/D",
                "reason": (
                    "Sem filtro NV-V robusto aplicado "
                    f"(min {ENTRY_FILTER_MIN_NV_MINUS_V:.0%}, "
                    f"amostra {ENTRY_FILTER_MIN_SAMPLE_SIZE})."
                ),
            }
        if str(theoretical_entry.get("direction", "WAIT") or "WAIT").upper() not in {
            "BUY",
            "SELL",
        }:
            return {
                "status": "OK",
                "parameter": self._entry_filter_parameter_text(rules),
                "reading": "N/D",
                "reason": "Sem direcao executavel; filtro aguardando BUY/SELL.",
            }
        blocked: list[str] = []
        passed: list[str] = []
        for rule in rules:
            present = self._entry_filter_indicator_present(
                row,
                str(rule["indicator"]),
                str(theoretical_entry.get("direction", "WAIT") or "WAIT"),
            )
            label = self._entry_filter_rule_label(rule)
            if present is None:
                # Regra robusta sem leitura online confiavel nao deve ser aplicada.
                continue
            if present:
                blocked.append(label)
            else:
                passed.append(label)
        if blocked:
            return {
                "status": "BLOQUEADO",
                "parameter": self._entry_filter_parameter_text(rules),
                "reading": " | ".join([*passed, *blocked]),
                "reason": "Filtro NV-V presente: " + " | ".join(blocked),
            }
        return {
            "status": "OK",
            "parameter": self._entry_filter_parameter_text(rules),
            "reading": " | ".join(passed) if passed else "SEM_LEITURA_APLICAVEL",
            "reason": "Filtros NV-V robustos ausentes na leitura atual.",
        }

    def _entry_filter_rules_from_research_row(
        self,
        active_research_row: object | None,
    ) -> list[dict[str, object]]:
        if active_research_row is None:
            return []
        sample_size = int(
            getattr(active_research_row, "lab_confidence_sample_size", 0)
            or getattr(active_research_row, "sample_size", 0)
            or 0
        )
        if sample_size < ENTRY_FILTER_MIN_SAMPLE_SIZE:
            return []
        metrics = dict(getattr(active_research_row, "lab_discrimination_metrics", {}) or {})
        rules: list[dict[str, object]] = []
        for indicator, metric in metrics.items():
            if indicator not in ENTRY_FILTER_SUPPORTED_INDICATORS:
                continue
            if not isinstance(metric, dict):
                continue
            try:
                winner_rate = float(metric.get("winner_rate", 0.0) or 0.0)
                loser_rate = float(metric.get("loser_rate", 0.0) or 0.0)
            except (TypeError, ValueError):
                continue
            edge = loser_rate - winner_rate
            if edge < ENTRY_FILTER_MIN_NV_MINUS_V:
                continue
            rules.append(
                {
                    "indicator": str(indicator),
                    "winner_rate": winner_rate,
                    "loser_rate": loser_rate,
                    "entry_edge": edge,
                    "sample_size": sample_size,
                }
            )
        sorted_rules = sorted(
            rules,
            key=lambda rule: (
                float(rule.get("entry_edge", 0.0) or 0.0),
                int(rule.get("sample_size", 0) or 0),
            ),
            reverse=True,
        )
        limit = self._entry_filter_rule_limit()
        if limit is None:
            return sorted_rules
        return sorted_rules[:limit]

    def _entry_filter_indicator_present(
        self,
        row: object,
        indicator: str,
        direction: str,
    ) -> bool | None:
        normalized_direction = str(direction or "WAIT").upper()
        if indicator == "ADX baixo":
            adx = self._optional_float(getattr(row, "adx", None))
            return None if adx is None else adx < ENTRY_FILTER_ADX_LOW_THRESHOLD
        if indicator == "ATR em queda":
            atr = self._optional_float(getattr(row, "atr", None))
            atr_average = self._optional_float(getattr(row, "atr_average", None))
            return None if atr is None or atr_average is None else atr < atr_average
        if indicator == "ATR subindo":
            atr = self._optional_float(getattr(row, "atr", None))
            atr_average = self._optional_float(getattr(row, "atr_average", None))
            return None if atr is None or atr_average is None else atr > atr_average
        if indicator == "Momentum contra":
            momentum = self._optional_float(getattr(row, "momentum", None))
            if momentum is None or normalized_direction not in {"BUY", "SELL"}:
                return None
            return momentum < 0.0 if normalized_direction == "BUY" else momentum > 0.0
        if indicator == "MACD hist divergente":
            macd = self._optional_float(getattr(row, "macd", None))
            macd_signal = self._optional_float(getattr(row, "macd_signal", None))
            if macd is None or macd_signal is None or normalized_direction not in {"BUY", "SELL"}:
                return None
            return macd < macd_signal if normalized_direction == "BUY" else macd > macd_signal
        return None

    def _entry_filter_parameter_text(self, rules: list[dict[str, object]]) -> str:
        if not rules:
            return "SEM_FILTRO_ROBUSTO"
        return " | ".join(
            f"{rule['indicator']} NV-V {float(rule['entry_edge']):+.0%}"
            for rule in rules
        )

    def _entry_filter_rule_label(self, rule: dict[str, object]) -> str:
        return (
            f"{rule['indicator']} V {float(rule['winner_rate']):.0%} x "
            f"NV {float(rule['loser_rate']):.0%} | "
            f"NV-V {float(rule['entry_edge']):+.0%}"
        )

    def _mt5_dynamic_exit_reading(
        self,
        row: object,
        research_plan: object,
    ) -> DynamicExitMarketReading:
        """Cria leitura de saida dinamica sem autorizar execucao demo."""
        policy = str(getattr(research_plan, "stop_management", "FIXED_STOP") or "FIXED_STOP")
        status = str(getattr(research_plan, "status", "SEM_PLANO") or "SEM_PLANO")
        side = str(getattr(row, "decision", "WAIT") or "WAIT").upper()
        reading = _DYNAMIC_EXIT_MARKET_STATE_CLASSIFIER.classify(
            DynamicExitMarketReading(
                symbol=str(getattr(row, "pair", "N/D") or "N/D"),
                side=side,
                is_positioned=status == "PLANO_VALIDO" and side in {"BUY", "SELL"},
                current_price=self._optional_float(getattr(row, "last_price", None)),
                entry_price=self._optional_float(
                    getattr(research_plan, "entry_price", None)
                ),
                stop_price=self._optional_float(getattr(research_plan, "stop", None)),
                target_price=self._optional_float(
                    getattr(research_plan, "target", None)
                ),
                atr=self._optional_float(getattr(row, "atr", None)),
                volatility=self._optional_float(getattr(row, "volatility", None)),
                momentum=self._optional_float(getattr(row, "momentum", None)),
                spread=self._optional_float(getattr(row, "spread", None)),
            )
        )
        if status != "PLANO_VALIDO":
            return DynamicExitMarketReading(
                symbol=reading.symbol,
                side=reading.side,
                is_positioned=reading.is_positioned,
                current_price=reading.current_price,
                entry_price=reading.entry_price,
                stop_price=reading.stop_price,
                target_price=reading.target_price,
                atr=reading.atr,
                volatility=reading.volatility,
                momentum=reading.momentum,
                spread=reading.spread,
                time_in_position_minutes=reading.time_in_position_minutes,
                state="BAD_EXECUTION_CONTEXT",
                r_multiple=reading.r_multiple,
                reason="Plano invalido ou ausente; saida dinamica mantida apenas em auditoria.",
                candidate_stop=reading.candidate_stop,
            )
        return reading

    def _mt5_dynamic_exit_recommendation(
        self,
        reading: DynamicExitMarketReading,
        research_plan: object,
    ) -> DynamicExitRecommendation:
        """Cria recomendacao de saida dinamica sem autorizar execucao demo."""
        policy = str(getattr(research_plan, "stop_management", "FIXED_STOP") or "FIXED_STOP")
        status = str(getattr(research_plan, "status", "SEM_PLANO") or "SEM_PLANO")
        return _DYNAMIC_EXIT_RECOMMENDATION_ENGINE.recommend(
            reading,
            policy=policy,
            plan_status=status,
        )

    def _mt5_dynamic_exit_simulation_decision(
        self,
        reading: DynamicExitMarketReading,
        recommendation: DynamicExitRecommendation,
        research_plan: object,
        row: object,
    ) -> DynamicExitSimulationDecision:
        """Calcula decisao paper de stop dinamico sem tocar no MT5."""
        return self.dynamic_exit_simulation_service.simulate(
            reading=reading,
            recommendation=recommendation,
            plan_status=str(getattr(research_plan, "status", "SEM_PLANO") or "SEM_PLANO"),
            enabled=self._dynamic_exit_simulation_enabled(),
            robot_armed=bool(self.mt5_demo_robot_service.enabled),
            candle_key=str(getattr(row, "last_candle_time", "N/D") or "N/D"),
            atr_multiplier=self._dynamic_exit_atr_multiplier(research_plan),
        )

    def _dynamic_exit_simulation_enabled(self) -> bool:
        configuration = self.configuration_service.get_configuration_data()
        return bool(getattr(configuration, "dynamic_exit_simulation_enabled", False))

    def _dynamic_exit_demo_sl_assisted_enabled(self) -> bool:
        configuration = self.configuration_service.get_configuration_data()
        return bool(
            getattr(
                configuration,
                "dynamic_exit_demo_sl_assisted_execution_enabled",
                False,
            )
        )

    def _dynamic_exit_atr_multiplier(self, research_plan: object) -> float:
        parameters = getattr(research_plan, "stop_management_parameters", {}) or {}
        for key in ("atr_multiplier", "multiplicador_atr", "stop_multiplier"):
            if key in parameters:
                return float(parameters[key] or 1.0)
        return 1.0

    def _latest_mt5_forex_row_for_timeframe(
        self,
        row: object,
        timeframe: str,
        *,
        allow_fetch_missing: bool = False,
    ) -> object:
        """Recalcula a linha Forex no timeframe do Lab, buscando se o cache faltar."""
        symbol = str(getattr(row, "pair", ""))
        normalized_timeframe = str(timeframe or getattr(row, "timeframe", "M1"))
        if not allow_fetch_missing:
            return row
        if normalized_timeframe.upper() == str(
            getattr(row, "timeframe", "") or ""
        ).upper():
            return row
        candles = self._latest_mt5_forex_candles(symbol, normalized_timeframe)
        if not candles:
            candles = self._load_mt5_forex_candles_for_view_row(
                symbol,
                normalized_timeframe,
                row,
            )
        if not candles:
            return row
        configuration = self.mt5_market_data_service._mt5_safe_mode_configuration(
            self.configuration_service.get_configuration_data()
        )
        uses_external_process = bool(
            self.mt5_market_data_service._provider_uses_external_mt5_process()
        )
        return self.mt5_market_data_service._analyze_pair(
            symbol,
            candles,
            configuration,
            microstructure=(
                {}
                if uses_external_process
                else self.mt5_market_data_service._symbol_microstructure(symbol)
            ),
            timeframe=normalized_timeframe,
            configured_candles=int(getattr(row, "configured_candles", 0) or 0),
            requested_candles=int(getattr(row, "requested_candles", 0) or 0),
            last_update=str(getattr(row, "last_update", "")),
            recalculate_research=False,
        )

    def _load_mt5_forex_candles_for_view_row(
        self,
        symbol: str,
        timeframe: str,
        row: object,
    ) -> list[object]:
        """Preenche cache ausente para evitar linha M1 exibida como timeframe do Lab."""
        if not symbol:
            return []
        try:
            timeframe_value = self.mt5_market_data_service._timeframe_value(timeframe)
            configuration = self.mt5_market_data_service._mt5_safe_mode_configuration(
                self.configuration_service.get_configuration_data()
            )
            requested = int(getattr(row, "requested_candles", 0) or 0)
            count = requested if requested > 0 else int(configuration.candles_loaded)
            count = max(configuration.slow_ma_period + 1, count)
            candles = list(
                self.mt5_market_data_service.provider.get_candles(
                    symbol,
                    timeframe_value,
                    count,
                )
            )
        except Exception:  # noqa: BLE001 - fallback visual nao deve quebrar dashboard
            return []
        self.mt5_market_data_service.latest_forex_candles[(symbol, timeframe)] = candles
        return candles

    def _mt5_research_trade_plan_for_view_row(
        self,
        row: DashboardMT5ForexSignalRowViewModel,
    ) -> MT5ResearchTradePlan:
        return self._mt5_research_trade_plan_for_data(
            symbol=row.pair,
            timeframe=row.lab_timeframe or row.timeframe,
            decision=row.decision,
            active_model=row.active_model,
            entry_status=row.theoretical_entry_status,
            entry_price=row.theoretical_entry_price,
            atr=row.atr,
            reason=row.theoretical_entry_reason,
            lab_parameters=row.lab_parameters,
            certification_demo_allowed=row.lab_ict_demo_allowed,
            certification_score=row.lab_ict_score,
            certification_grade=row.lab_ict_grade,
            certification_status=row.lab_ict_status,
            certification_usage=row.lab_ict_usage,
            certification_rejection_reasons=row.lab_ict_rejection_reasons,
            alpha_id=row.lab_alpha_id,
            alpha_version=row.lab_alpha_version,
            beta_id=row.beta_id,
            beta_version=row.beta_version,
            beta_mode=row.beta_mode,
        )

    def _mt5_research_trade_plan_for_data(
        self,
        *,
        symbol: str,
        timeframe: str,
        decision: str,
        active_model: str,
        entry_status: str,
        entry_price: object,
        atr: object,
        reason: str,
        lab_parameters: dict[str, str] | None = None,
        certification_demo_allowed: bool = True,
        certification_score: float = 100.0,
        certification_grade: str = "A+",
        certification_status: str = "CERTIFICADA_A_PLUS",
        certification_usage: str = "Operacao automatica Demo liberada.",
        certification_rejection_reasons: tuple[str, ...] = (),
        alpha_id: str = "ALPHA001",
        alpha_version: str = "v1",
        beta_id: str = "BETA001",
        beta_version: str = "BETA v1",
        beta_mode: str = "PROTECT_ONLY",
    ) -> MT5ResearchTradePlan:
        parameters = lab_parameters or {}
        beta_id, beta_version, beta_mode, beta_reason = (
            self._mt5_beta_descriptor_from_parameters(
                parameters,
                beta_id=beta_id,
                beta_version=beta_version,
                beta_mode=beta_mode,
            )
        )
        beta_id = "BETA003"
        beta_version = "FIXED_STOP_MANAGER"
        beta_mode = "FIXED_SL_TP"
        beta_reason = (
            "M1 encerra pelo primeiro toque no SL ou TP definidos pelo Lab."
        )
        plan = self.mt5_research_trade_plan_engine.build_plan(
            MT5ResearchTradePlanInput(
                symbol=symbol,
                timeframe=timeframe,
                decision=decision,
                entry_signal_status=entry_status,
                entry_price=self._optional_float(entry_price),
                atr=self._optional_float(atr),
                active_model=active_model,
                reason=reason,
                atr_stop_factor=self._optional_float(
                    parameters.get("atr_stop_factor")
                ),
                research_risk_reward=self._optional_float(
                    parameters.get("rr")
                ),
                stop_management="FIXED_STOP",
                stop_management_parameters=dict(parameters),
                alpha_id=str(parameters.get("alpha") or alpha_id or "ALPHA001"),
                alpha_version=str(parameters.get("alpha_version") or alpha_version or "v1"),
                beta_id=beta_id,
                beta_version=beta_version,
                beta_mode=beta_mode,
                operational_eligible=(
                    not self._mt5_research_only_parameters(parameters)
                ),
                certification_demo_allowed=certification_demo_allowed,
                certification_score=certification_score,
                certification_grade=certification_grade,
                certification_status=certification_status,
                certification_usage=certification_usage,
                certification_rejection_reasons=certification_rejection_reasons,
            )
        )
        if plan.status == "RESEARCH_ONLY":
            return plan
        return replace(
            plan,
            stop_management=LAB_FIXED_EXIT_POLICY,
            stop_management_reason=(
                "M1 preserva o SL inicial e o TP definidos pelo Lab; o Position "
                "Manager apenas audita e nao altera a posicao."
            ),
            beta_mode="FIXED_SL_TP",
            beta_reason=beta_reason,
            diagnostics=tuple(plan.diagnostics)
            + ("M1: SL/TP fixos; Position Manager somente auditoria.",),
        )

    def _mt5_beta_descriptor_from_parameters(
        self,
        parameters: dict[str, object] | None,
        *,
        beta_id: str = "BETA001",
        beta_version: str = "BETA v1",
        beta_mode: str = "PROTECT_ONLY",
        beta_reason: str = "Position Manager administra a saida apos a entrada.",
    ) -> tuple[str, str, str, str]:
        """Deriva a Beta operacional pela politica de saida vencedora do Lab."""
        values = parameters or {}
        resolved_beta_id = str(values.get("beta_id") or beta_id or "BETA001").upper()
        resolved_beta_version = str(values.get("beta_version") or beta_version or "BETA v1")
        resolved_beta_mode = str(values.get("beta_mode") or beta_mode or "PROTECT_ONLY")
        resolved_beta_reason = str(
            values.get("beta_reason")
            or beta_reason
            or "Position Manager administra a saida apos a entrada."
        )
        beta_number = self._mt5_beta_number(resolved_beta_id)
        if beta_number is not None and beta_number >= 3:
            return (
                resolved_beta_id,
                resolved_beta_version,
                resolved_beta_mode,
                resolved_beta_reason,
            )
        policy = str(values.get("stop_management", "") or "").upper()
        by_policy = {
            "FIXED_STOP": (
                "BETA003",
                "FIXED_STOP_MANAGER",
                "FIXED_STOP_ONLY",
                "Pesquisa de stop: manter stop inicial em R sem saida FULL.",
            ),
            "BREAK_EVEN": (
                "BETA004",
                "BREAK_EVEN_MANAGER",
                "BREAK_EVEN_ONLY",
                "Pesquisa de stop: proteger capital movendo stop para entrada sem saida FULL.",
            ),
            "ATR_TRAILING_STOP": (
                "BETA005",
                "ATR_TRAILING_STOP_MANAGER",
                "ATR_TRAILING_ONLY",
                "Pesquisa de stop: acompanhar preco com trailing por ATR sem saida FULL.",
            ),
            "CHANDELIER_EXIT": (
                "BETA006",
                "CHANDELIER_STOP_MANAGER",
                "CHANDELIER_ONLY",
                "Pesquisa de stop: seguir maxima/minima por Chandelier sem saida FULL.",
            ),
            "PARABOLIC_SAR": (
                "BETA007",
                "PARABOLIC_SAR_MANAGER",
                "PARABOLIC_SAR_ONLY",
                "Pesquisa de stop: seguir Parabolic SAR sem saida FULL.",
            ),
            "DONCHIAN_CHANNEL_STOP": (
                "BETA008",
                "DONCHIAN_STOP_MANAGER",
                "DONCHIAN_STOP_ONLY",
                "Pesquisa de stop: usar canal Donchian como protecao sem saida FULL.",
            ),
            "MOVING_AVERAGE_EXIT": (
                "BETA009",
                "MOVING_AVERAGE_STOP_MANAGER",
                "MA_STOP_ONLY",
                "Pesquisa de stop: acompanhar media movel sem saida FULL.",
            ),
            "TIME_STOP": (
                "BETA010",
                "TIME_STOP_MANAGER",
                "TIME_STOP_ONLY",
                "Pesquisa de stop: limitar tempo maximo de permanencia sem saida FULL.",
            ),
            "VOLATILITY_STOP": (
                "BETA011",
                "VOLATILITY_STOP_MANAGER",
                "VOLATILITY_STOP_ONLY",
                "Pesquisa de stop: adaptar protecao ao regime de volatilidade sem saida FULL.",
            ),
        }
        return by_policy.get(
            policy,
            (
                resolved_beta_id,
                resolved_beta_version,
                resolved_beta_mode,
                resolved_beta_reason,
            ),
        )

    def _mt5_beta_number(self, beta_id: str) -> int | None:
        raw = str(beta_id or "").upper().replace("BETA", "", 1)
        try:
            return int(raw)
        except ValueError:
            return None

    def _active_mt5_research_model(
        self,
        research: DashboardMT5HeuristicResearchViewModel | None,
    ) -> str:
        if research is None:
            return "TREND_MOMENTUM"
        best_scenario = getattr(research, "best_scenario", None)
        if best_scenario is not None and self._mt5_research_only_parameters(
            dict(getattr(best_scenario, "parameters", {}) or {})
        ):
            return "TREND_MOMENTUM"
        model = str(getattr(research, "best_heuristic", "") or "")
        if model in self._mt5_supported_research_models():
            return model
        return "TREND_MOMENTUM"

    def _active_mt5_research_models_by_market(
        self,
        research: DashboardMT5HeuristicResearchViewModel | None,
    ) -> dict[tuple[str, str], str]:
        if research is None:
            return {}
        models: dict[tuple[str, str], str] = {}
        for row in list(getattr(research, "rows", []) or []):
            pair = str(getattr(row, "pair", "") or "").upper()
            timeframe = self._research_row_winner_timeframe(row)
            model = str(getattr(row, "recommended_heuristic", "") or "")
            configuration = dict(getattr(row, "final_configuration", {}) or {})
            if (
                not pair
                or self._mt5_research_only_parameters(configuration)
                or model not in self._mt5_supported_research_models()
            ):
                continue
            models[(pair, timeframe)] = model
            models.setdefault((pair, ""), model)
        return models

    def _active_mt5_research_rows_by_market(
        self,
        research: DashboardMT5HeuristicResearchViewModel | None,
    ) -> dict[tuple[str, str], object]:
        if research is None:
            return {}
        rows: dict[tuple[str, str], object] = {}
        for row in list(getattr(research, "rows", []) or []):
            pair = str(getattr(row, "pair", "") or "").upper()
            timeframe = self._research_row_winner_timeframe(row)
            model = str(getattr(row, "recommended_heuristic", "") or "")
            configuration = dict(getattr(row, "final_configuration", {}) or {})
            if (
                not pair
                or self._mt5_research_only_parameters(configuration)
                or model not in self._mt5_supported_research_models()
            ):
                continue
            rows[(pair, timeframe)] = row
            rows.setdefault((pair, ""), row)
        return rows

    def _research_row_winner_timeframe(self, row: object) -> str:
        """Retorna o timeframe vencedor definido pelo Lab para uma linha."""
        configuration = dict(getattr(row, "final_configuration", {}) or {})
        return str(
            configuration.get(
                "timeframe",
                getattr(row, "ideal_timeframe", getattr(row, "timeframe", "")),
            )
            or ""
        ).upper()

    def _active_mt5_research_row_for_source_row(
        self,
        row: object,
        active_rows: dict[tuple[str, str], object],
    ) -> object | None:
        pair = str(getattr(row, "pair", "") or "").upper()
        timeframe = str(getattr(row, "timeframe", "") or "").upper()
        return active_rows.get((pair, timeframe)) or active_rows.get((pair, ""))

    def _active_mt5_research_model_for_row(
        self,
        row: object,
        active_models: dict[tuple[str, str], str],
        research: DashboardMT5HeuristicResearchViewModel | None,
    ) -> str:
        pair = str(getattr(row, "pair", "") or "").upper()
        timeframe = str(getattr(row, "timeframe", "") or "").upper()
        return (
            active_models.get((pair, timeframe))
            or active_models.get((pair, ""))
            or self._active_mt5_research_model(research)
        )

    def _active_model_candidate(
        self,
        row: object,
        active_model: str,
        parameters: dict[str, str] | None = None,
    ) -> dict[str, object]:
        if str(getattr(row, "status", "")).upper() != "OK":
            return {
                "heuristic": active_model,
                "decision": "WAIT",
                "score": 0.0,
                "reason": str(getattr(row, "reason", "Par sem dados MT5.")),
            }
        if parameters:
            return self._mt5_parameterized_candidate(row, active_model, parameters)
        if active_model == "MA_RSI_FILTER":
            return self._ma_rsi_candidate(row)
        if active_model == "RSI_REVERSAL":
            return self._rsi_reversal_candidate(row)
        return self._trend_momentum_candidate(row)

    def _active_model_indicators(
        self,
        row: object,
        active_model: str,
        parameters: dict[str, str] | None = None,
    ) -> tuple[str, ...]:
        if parameters:
            return tuple(
                f"{key}={value}"
                for key, value in parameters.items()
                if key not in {"alpha", "modelo", "timeframe"}
            )
        if active_model == "MA_RSI_FILTER":
            return (
                f"Media curta={self._format_optional_float(getattr(row, 'short_average', None))}",
                f"Media longa={self._format_optional_float(getattr(row, 'long_average', None))}",
                f"RSI={self._format_optional_float(getattr(row, 'rsi', None), 2)}",
            )
        if active_model == "RSI_REVERSAL":
            return (
                f"RSI={self._format_optional_float(getattr(row, 'rsi', None), 2)}",
            )
        return (
            f"Tendencia={getattr(row, 'trend', 'N/D')}",
            f"Momentum={self._format_optional_percent(getattr(row, 'momentum', None))}",
            f"Volatilidade={self._format_optional_percent(getattr(row, 'volatility', None))}",
        )

    def _lab_parameters_from_research_row(
        self,
        active_research_row: object | None,
    ) -> dict[str, str]:
        if active_research_row is None:
            return {}
        parameters = dict(getattr(active_research_row, "final_configuration", {}) or {})
        if self._mt5_research_only_parameters(parameters):
            return {}
        model = str(
            parameters.get(
                "modelo",
                getattr(active_research_row, "recommended_heuristic", ""),
            )
            or ""
        )
        if model:
            parameters["modelo"] = model
        timeframe = str(
            parameters.get(
                "timeframe",
                getattr(active_research_row, "ideal_timeframe", ""),
            )
            or ""
        )
        if timeframe:
            parameters["timeframe"] = timeframe
        if str(parameters.get("atr_stop_factor", "")).strip():
            parameters.setdefault(
                "atr_trailing_factor",
                str(parameters.get("atr_stop_factor", "2.0")),
            )
            parameters.setdefault("atr_trailing_activation_rr", "1.0")
        return {str(key): str(value) for key, value in parameters.items()}

    def _mt5_supported_research_models(self) -> set[str]:
        return {
            "TREND_MOMENTUM",
            "MA_RSI_FILTER",
            "RSI_REVERSAL",
            "TREND_PULLBACK",
            "BREAKOUT_CONSOLIDATION",
            "DONCHIAN_BREAKOUT",
            "ADX_TREND_STRENGTH",
            "MACD_MOMENTUM_SHIFT",
            "BOLLINGER_VOLATILITY_EXPANSION",
            "ATR_VOLATILITY_REGIME",
            "DONCHIAN_STRUCTURE_BREAKOUT",
            "PIVOT_REJECTION",
            "VWAP_MEAN_REVERSION",
            "SUPPORT_RESISTANCE_REACTION",
            "MULTI_TIMEFRAME_ALIGNMENT",
            "LIQUIDITY_SPREAD_FILTER",
            "BETA002_REVERSAL_SIGNAL",
        }

    def _theoretical_entry_for_row(
        self,
        row: object,
        active_model: str,
        parameters: dict[str, str] | None = None,
        candidate: dict[str, object] | None = None,
    ) -> dict[str, object]:
        pair = str(getattr(row, "pair", "") or "")
        timeframe = str(getattr(row, "timeframe", "") or "")
        candidate = candidate or self._active_model_candidate(row, active_model, parameters)
        decision = str(candidate.get("decision", "WAIT")).upper()
        if decision not in {"BUY", "SELL"}:
            return {
                "status": "FORA_DA_ZONA_DE_INTERESSE",
                "candle": "N/D",
                "price": None,
                "direction": "WAIT",
                "reason": (
                    "Modelo ativo sem entrada autorizada na zona de interesse. "
                    f"Zona atual: {self._mt5_zone_context(row)}."
                ),
            }
        candles = self._latest_mt5_forex_candles(pair, timeframe)
        if not candles:
            return {
                "status": "SEM_DADOS",
                "candle": "N/D",
                "price": None,
                "direction": "WAIT",
                "reason": "Candles MT5 nao disponiveis em memoria.",
            }
        trigger = self._current_zone_entry_trigger(
            row,
            candles,
            active_model,
            parameters,
            candidate,
        )
        if trigger is None:
            return {
                "status": "FORA_DA_ZONA_DE_INTERESSE",
                "candle": "N/D",
                "price": None,
                "direction": "WAIT",
                "reason": (
                    "Modelo ativo sem entrada autorizada na zona de interesse. "
                    f"Zona atual: {self._mt5_zone_context(row)}."
                ),
            }
        return trigger

    def _current_zone_entry_trigger(
        self,
        row: object,
        candles: list[object],
        active_model: str,
        parameters: dict[str, str] | None = None,
        candidate: dict[str, object] | None = None,
    ) -> dict[str, object] | None:
        candidate = candidate or self._active_model_candidate(row, active_model, parameters)
        decision = str(candidate.get("decision", "WAIT")).upper()
        if decision not in {"BUY", "SELL"}:
            return None
        zone_label = self._mt5_zone_label_for_direction(row, decision)
        if not self._mt5_zone_allows_direction(zone_label, decision):
            if self._mt5_regime_allows_continuation(row, active_model, decision):
                zone_label = "REGIME AUTORIZADO"
            else:
                return None
        candle = candles[-1]
        price = self._optional_float(getattr(row, "last_price", None))
        if price is None or price <= 0:
            price = self._optional_float(getattr(candle, "fechamento", None))
        if price is None or price <= 0:
            return None
        return {
            "status": "SINAL_TEORICO",
            "candle": str(getattr(candle, "data", "N/D")),
            "price": price,
            "direction": decision,
            "reason": (
                f"{active_model}: entrada {decision} na zona de interesse "
                f"{zone_label}. {candidate.get('reason', '')}"
            ),
        }

    def _mt5_regime_allows_continuation(
        self,
        row: object,
        active_model: str,
        decision: str,
    ) -> bool:
        model = str(active_model or "").upper()
        if model != "TREND_MOMENTUM":
            return False
        trend = str(getattr(row, "trend", "INDEFINIDA") or "INDEFINIDA").upper()
        momentum = float(getattr(row, "momentum", 0.0) or 0.0)
        rsi = float(getattr(row, "rsi", 50.0) or 50.0)
        direction = str(decision or "").upper()
        if direction == "BUY":
            return trend == "ALTA" and momentum > 0 and rsi < 70.0
        if direction == "SELL":
            return trend == "BAIXA" and momentum < 0 and rsi > 30.0
        return False

    def _mt5_zone_allows_direction(self, zone_label: str, decision: str) -> bool:
        zone = str(zone_label or "").upper()
        direction = str(decision or "").upper()
        if zone in {"PIVO", "ZONA DE VALOR"} and direction in {"BUY", "SELL"}:
            return True
        if direction == "BUY":
            return zone == "SUPORTE"
        if direction == "SELL":
            return zone == "RESISTENCIA"
        return False

    def _mt5_zone_label_for_direction(self, row: object, decision: str) -> str:
        direction = str(decision or "").upper()
        price = self._optional_float(getattr(row, "last_price", None))
        support = self._optional_float(getattr(row, "support", None))
        resistance = self._optional_float(getattr(row, "resistance", None))
        pivot = self._optional_float(getattr(row, "pivot", None))
        atr = self._optional_float(getattr(row, "atr", None)) or 0.0
        if price is None or price <= 0:
            return "SEM PRECO"
        tolerance = max(atr * 1.5, abs(price) * 0.003)
        near_support = support is not None and abs(price - support) <= tolerance
        near_resistance = (
            resistance is not None and abs(price - resistance) <= tolerance
        )
        if direction == "BUY" and near_support:
            return "SUPORTE"
        if direction == "SELL" and near_resistance:
            return "RESISTENCIA"
        if pivot is not None and abs(price - pivot) <= tolerance:
            return "PIVO"
        if near_support:
            return "SUPORTE"
        if near_resistance:
            return "RESISTENCIA"
        return self._mt5_zone_label(row)

    def _mt5_zone_label(self, row: object) -> str:
        price = self._optional_float(getattr(row, "last_price", None))
        support = self._optional_float(getattr(row, "support", None))
        resistance = self._optional_float(getattr(row, "resistance", None))
        pivot = self._optional_float(getattr(row, "pivot", None))
        atr = self._optional_float(getattr(row, "atr", None)) or 0.0
        ema_mid = self._optional_float(getattr(row, "ema_mid", None))
        mid_average = self._optional_float(getattr(row, "mid_average", None))
        if price is None or price <= 0:
            return "SEM PRECO"
        tolerance = max(atr * 1.5, abs(price) * 0.003)
        if support is not None and abs(price - support) <= tolerance:
            return "SUPORTE"
        if resistance is not None and abs(price - resistance) <= tolerance:
            return "RESISTENCIA"
        if pivot is not None and abs(price - pivot) <= tolerance:
            return "PIVO"
        anchor = ema_mid if ema_mid is not None else mid_average
        value_tolerance = max(atr * 5.0, abs(price) * 0.02)
        if anchor is not None and abs(price - anchor) <= value_tolerance:
            return "ZONA DE VALOR"
        if support is not None and resistance is not None and support < price < resistance:
            return "MEIO DO RANGE"
        return "FORA DA ZONA"

    def _mt5_zone_context(self, row: object) -> str:
        label = self._mt5_zone_label(row)
        support = self._optional_float(getattr(row, "support", None))
        resistance = self._optional_float(getattr(row, "resistance", None))
        pivot = self._optional_float(getattr(row, "pivot", None))
        return (
            f"{label} | suporte={self._format_optional_float(support)} "
            f"resistencia={self._format_optional_float(resistance)} "
            f"pivot={self._format_optional_float(pivot)}"
        )

    def _latest_mt5_forex_candles(
        self,
        pair: str,
        timeframe: str,
    ) -> list[object]:
        candles_by_market = getattr(
            self.mt5_market_data_service,
            "latest_forex_candles",
            {},
        )
        if not isinstance(candles_by_market, dict):
            return []
        normalized_pair = pair.upper()
        normalized_timeframe = timeframe.upper()
        return list(
            candles_by_market.get((normalized_pair, normalized_timeframe))
            or candles_by_market.get((normalized_pair, ""))
            or []
        )

    def _find_theoretical_entry_trigger(
        self,
        source_row: object,
        candles: list[object],
        active_model: str,
        parameters: dict[str, str] | None = None,
    ) -> dict[str, object] | None:
        minimum = self._theoretical_entry_minimum_candles(active_model)
        if len(candles) < minimum + 1:
            return None
        previous_decision = "WAIT"
        latest_trigger: dict[str, object] | None = None
        for index in range(minimum - 1, len(candles)):
            snapshot = self._theoretical_entry_snapshot(
                source_row,
                candles[: index + 1],
            )
            candidate = self._active_model_candidate(snapshot, active_model, parameters)
            decision = str(candidate.get("decision", "WAIT"))
            if previous_decision == "WAIT" and decision in {"BUY", "SELL"}:
                candle = candles[index]
                latest_trigger = {
                    "status": "SINAL_TEORICO",
                    "candle": str(getattr(candle, "data", "N/D")),
                    "price": float(getattr(candle, "fechamento", 0.0) or 0.0),
                    "direction": decision,
                    "reason": f"{active_model}: {candidate.get('reason', '')}",
                }
            previous_decision = decision
        if latest_trigger is None:
            return None
        current = self._active_model_candidate(
            self._theoretical_entry_snapshot(source_row, candles),
            active_model,
            parameters,
        )
        previous = self._active_model_candidate(
            self._theoretical_entry_snapshot(source_row, candles[:-1]),
            active_model,
            parameters,
        )
        current_decision = str(current.get("decision", "WAIT"))
        previous_decision = str(previous.get("decision", "WAIT"))
        if previous_decision == "WAIT" and current_decision in {"BUY", "SELL"}:
            return latest_trigger
        return None

    def _theoretical_entry_minimum_candles(self, active_model: str) -> int:
        configuration = self.configuration_service.get_configuration_data()
        slow_ma = int(getattr(configuration, "quantitative_score_slow_ma_period", 21))
        feature_lookback = int(
            getattr(configuration, "quantitative_score_feature_lookback", 10)
        )
        rsi_period = int(getattr(configuration, "quantitative_score_rsi_period", 14))
        if active_model == "RSI_REVERSAL":
            return rsi_period + 1
        if active_model == "MA_RSI_FILTER":
            return max(slow_ma, rsi_period) + 1
        return max(slow_ma, feature_lookback) + 1

    def _theoretical_entry_snapshot(
        self,
        source_row: object,
        candles: list[object],
    ) -> object:
        from types import SimpleNamespace

        closes = [float(getattr(candle, "fechamento", 0.0) or 0.0) for candle in candles]
        configuration = self.configuration_service.get_configuration_data()
        fast_ma = int(getattr(configuration, "quantitative_score_fast_ma_period", 9))
        slow_ma = int(getattr(configuration, "quantitative_score_slow_ma_period", 21))
        feature_lookback = int(
            getattr(configuration, "quantitative_score_feature_lookback", 10)
        )
        volatility_period = int(
            getattr(configuration, "quantitative_score_atr_period", 14)
        )
        rsi_period = int(getattr(configuration, "quantitative_score_rsi_period", 14))
        short_average = self._mean_last(closes, fast_ma)
        long_average = self._mean_last(closes, slow_ma)
        ema_fast = self._ema_last(closes, fast_ma)
        ema_slow = self._ema_last(closes, slow_ma)
        ema_mid = self._ema_last(closes, max(fast_ma + 1, (fast_ma + slow_ma) // 2))
        historical_ema_values = {
            period: self._ema_last(closes, period)
            for period in (9, 20, 21, 50, 100, 200)
        }
        momentum = self._momentum_last(closes, feature_lookback)
        volatility = self._volatility_last(closes, volatility_period)
        rsi = self._rsi_last(closes, rsi_period)
        market_structure = self._theoretical_entry_market_structure(candles)
        atr_average = self._atr_average_from_candles(
            candles,
            volatility_period,
            min(50, max(1, len(candles))),
        )
        macd, macd_signal = self._macd_last(closes, 12, 26, 9)
        tick_volume_average = self._volume_average_from_candles(
            candles,
            min(50, max(1, len(candles))),
        )
        adx_window = candles[-(volatility_period * 3 + 1) :]
        adx = self._adx_from_candles(adx_window, volatility_period)
        bollinger_upper, bollinger_lower = self.mt5_market_data_service._bollinger(
            closes,
            min(20, max(1, len(closes))),
            2.0,
        )
        return SimpleNamespace(
            pair=getattr(source_row, "pair", "N/D"),
            timeframe=getattr(source_row, "timeframe", "H1"),
            status=getattr(source_row, "status", "OK"),
            last_price=closes[-1] if closes else getattr(source_row, "last_price", None),
            trend=self._trend_from_averages(short_average, long_average),
            momentum=momentum,
            volatility=volatility,
            rsi=rsi,
            short_average=short_average,
            long_average=long_average,
            mid_average=getattr(source_row, "mid_average", None),
            ema_fast=ema_fast,
            ema_mid=ema_mid,
            ema_slow=ema_slow,
            adx=adx,
            macd=macd,
            macd_signal=macd_signal,
            atr=market_structure["atr"],
            atr_average=atr_average,
            bollinger_upper=bollinger_upper,
            bollinger_lower=bollinger_lower,
            tick_volume=(
                int(getattr(candles[-1], "volume", 0) or 0) if candles else None
            ),
            tick_volume_average=tick_volume_average,
            day_high=market_structure["day_high"],
            day_low=market_structure["day_low"],
            donchian_high=market_structure["donchian_high"],
            donchian_low=market_structure["donchian_low"],
            pivot=market_structure["pivot"],
            vwap=market_structure["vwap"],
            z_score=market_structure["z_score"],
            support=market_structure["support"],
            resistance=market_structure["resistance"],
            swing_high=market_structure["swing_high"],
            swing_low=market_structure["swing_low"],
            spread=getattr(source_row, "spread", None),
            spread_average=getattr(source_row, "spread_average", None),
            confidence=getattr(source_row, "confidence", 0.55),
            reason=getattr(source_row, "reason", ""),
            historical_closes=tuple(closes[-500:]),
            historical_ema_values=historical_ema_values,
        )

    def _theoretical_entry_market_structure(
        self,
        candles: list[object],
    ) -> dict[str, float | None]:
        structure: dict[str, float | None] = {
            "atr": None,
            "day_high": None,
            "day_low": None,
            "donchian_high": None,
            "donchian_low": None,
            "pivot": None,
            "vwap": None,
            "z_score": None,
            "support": None,
            "resistance": None,
            "swing_high": None,
            "swing_low": None,
        }
        if not candles:
            return structure
        closes = [float(getattr(candle, "fechamento", 0.0) or 0.0) for candle in candles]
        try:
            structure["atr"] = self.mt5_market_data_service._atr(
                candles,
                min(14, max(1, len(candles))),
            )
            structure["day_high"], structure["day_low"] = (
                self.mt5_market_data_service._session_high_low(candles)
            )
            structure["donchian_high"], structure["donchian_low"] = (
                self.mt5_market_data_service._donchian(candles, min(20, len(candles)))
            )
            structure["pivot"] = self.mt5_market_data_service._pivot(candles)
            structure["vwap"] = self.mt5_market_data_service._vwap(candles)
            structure["z_score"] = self.mt5_market_data_service._z_score(
                closes,
                min(20, len(closes)),
            )
            structure["support"], structure["resistance"] = (
                self.mt5_market_data_service._support_resistance(
                    candles,
                    min(20, len(candles)),
                )
            )
            structure["swing_high"], structure["swing_low"] = (
                self.mt5_market_data_service._swing_high_low(
                    candles,
                    min(5, len(candles)),
                )
            )
        except Exception:  # noqa: BLE001 - estrutura auxiliar nao deve quebrar painel
            return structure
        return structure

    def _mean_last(self, values: list[float], period: int) -> float:
        if not values:
            return 0.0
        return sum(values[-period:]) / len(values[-period:])

    def _momentum_last(self, values: list[float], period: int) -> float:
        if len(values) <= period or values[-period - 1] == 0:
            return 0.0
        return (values[-1] - values[-period - 1]) / values[-period - 1]

    def _volatility_last(self, values: list[float], period: int) -> float:
        if len(values) < 2:
            return 0.0
        returns = []
        selected = values[-(period + 1):]
        for previous, current in zip(selected[:-1], selected[1:]):
            if previous:
                returns.append((current - previous) / previous)
        if not returns:
            return 0.0
        average = sum(returns) / len(returns)
        variance = sum((item - average) ** 2 for item in returns) / len(returns)
        return math.sqrt(variance)

    def _rsi_last(self, values: list[float], period: int) -> float:
        if len(values) <= period:
            return 50.0
        gains = []
        losses = []
        selected = values[-(period + 1):]
        for previous, current in zip(selected[:-1], selected[1:]):
            change = current - previous
            gains.append(max(change, 0.0))
            losses.append(abs(min(change, 0.0)))
        average_gain = sum(gains) / period
        average_loss = sum(losses) / period
        if average_loss == 0:
            return 100.0
        relative_strength = average_gain / average_loss
        return 100.0 - (100.0 / (1.0 + relative_strength))

    def _trend_from_averages(self, short_average: float, long_average: float) -> str:
        if short_average > long_average:
            return "ALTA"
        if short_average < long_average:
            return "BAIXA"
        return "INDEFINIDA"

    def _optional_float(self, value: object) -> float | None:
        if value is None:
            return None
        try:
            return float(value)
        except (TypeError, ValueError):
            return None

    def _positive_float(self, value: object, default: float) -> float:
        parsed = self._optional_float(value)
        if parsed is None or parsed <= 0.0:
            return float(default)
        return float(parsed)

    def _format_optional_float(
        self,
        value: object,
        decimals: int = 5,
    ) -> str:
        if value is None:
            return "N/D"
        return f"{float(value):.{decimals}f}"

    def _format_optional_percent(self, value: object) -> str:
        if value is None:
            return "N/D"
        return f"{float(value):.2%}"

    def _to_view_model_mt5_connection_diagnostic(
        self,
        diagnostic: object,
    ) -> DashboardMT5ConnectionDiagnosticViewModel:
        return DashboardMT5ConnectionDiagnosticViewModel(
            connection_status=str(getattr(diagnostic, "connection_status", "OFFLINE")),
            steps=[
                DashboardMT5DiagnosticStepViewModel(
                    name=str(getattr(step, "name", "N/D")),
                    status=str(getattr(step, "status", "FALHOU")),
                    message=str(getattr(step, "message", "")),
                    last_error_code=getattr(step, "last_error_code", None),
                    last_error_message=str(
                        getattr(step, "last_error_message", "")
                    ),
                )
                for step in getattr(diagnostic, "steps", ()) or ()
            ],
            last_error_code=getattr(diagnostic, "last_error_code", None),
            last_error_message=str(getattr(diagnostic, "last_error_message", "")),
            terminal_path=str(getattr(diagnostic, "terminal_path", "N/D")),
            build=str(getattr(diagnostic, "build", "N/D")),
            server=str(getattr(diagnostic, "server", "N/D")),
            account=str(getattr(diagnostic, "account", "N/D")),
            connected=bool(getattr(diagnostic, "connected", False)),
            trade_allowed=bool(getattr(diagnostic, "trade_allowed", False)),
            community_connection=bool(
                getattr(diagnostic, "community_connection", False)
            ),
            failed_call=str(getattr(diagnostic, "failed_call", "")),
            diagnostic_message=str(
                getattr(diagnostic, "diagnostic_message", "")
            ),
            executed_at=format_dashboard_timestamp(
                getattr(diagnostic, "executed_at", "")
            ),
        )

    def _to_view_model_mt5_heuristic_research(
        self,
        data: DashboardData,
    ) -> DashboardMT5HeuristicResearchViewModel:
        forex = data.mt5_forex_signals
        source_rows = list(getattr(forex, "pairs", []) or [])
        scenario_ranking = self._mt5_research_scenario_ranking(
            source_rows,
            data.configuration_data,
        )
        best_scenarios = self._best_mt5_scenarios_by_pair(scenario_ranking)
        scenario_by_market = {
            str(scenario.pair).upper(): scenario
            for scenario in best_scenarios
        }
        priority_event = self._priority_event_summary(scenario_ranking)
        rows = []
        for pair in self._ordered_mt5_research_pairs(source_rows):
            scenario = scenario_by_market.get(pair)
            if scenario is None:
                source_row = self._find_mt5_forex_row(forex, pair)
                if source_row is not None:
                    rows.append(self._mt5_heuristic_research_row(source_row))
            else:
                rows.append(
                    self._mt5_heuristic_research_row_from_scenario(
                        scenario,
                        scenario_ranking,
                    )
                )
        ranked = [
            row
            for row in rows
            if row.status == "APROVADO" and row.recommended_heuristic != "WAIT_NO_EDGE"
        ]
        if not rows:
            return DashboardMT5HeuristicResearchViewModel(
                rows=[],
                status="SEM_DADOS",
                timeframe=str(getattr(forex, "timeframe", "M1")),
                source="MT5_RESEARCH_SNAPSHOT",
                message=(
                    "Nenhum snapshot MT5 carregado para calibracao. Execute "
                    "Pesquisa MT5 no Research Lab."
                ),
            )
        if not ranked:
            return DashboardMT5HeuristicResearchViewModel(
                rows=rows,
                scenario_ranking=scenario_ranking,
                best_scenarios_by_market=best_scenarios,
                priority_event_mode=priority_event["mode"],
                priority_event_type=priority_event["type"],
                priority_event_context=priority_event["context"],
                priority_event_reason=priority_event["reason"],
                status="SEM_HEURISTICA_APROVADA",
                timeframe=str(getattr(forex, "timeframe", "M1")),
                candles_loaded=sum(
                    int(getattr(row, "received_candles", 0) or 0)
                    for row in list(getattr(forex, "pairs", []) or [])
                ),
                source="MT5_RESEARCH_SNAPSHOT",
                message=(
                    "Nenhuma heuristica MT5 passou nos criterios minimos "
                    "da calibracao sob demanda."
                ),
            )
        best = max(
            ranked,
            key=self._mt5_research_row_rank,
        )
        best_scenario = next(
            (
                scenario
                for scenario in best_scenarios
                if scenario.pair == best.pair
                and scenario.timeframe == best.timeframe
                and scenario.model == best.recommended_heuristic
                and scenario.decision == best.decision
                and str(scenario.parameters.get("alpha", "")).upper()
                == str(best.final_configuration.get("alpha", "")).upper()
            ),
            None,
        )
        source_row = self._find_mt5_forex_row(forex, best.pair)
        return DashboardMT5HeuristicResearchViewModel(
            rows=rows,
            scenario_ranking=scenario_ranking,
            best_scenarios_by_market=best_scenarios,
            best_scenario=best_scenario,
            best_pair=best.pair,
            best_heuristic=best.recommended_heuristic,
            best_score=best.score,
            best_decision=best.decision,
            best_confidence=best.confidence,
            priority_event_mode=priority_event["mode"],
            priority_event_type=priority_event["type"],
            priority_event_context=priority_event["context"],
            priority_event_reason=priority_event["reason"],
            winner_configuration=self._winner_model_configuration(
                data.configuration_data,
                best.recommended_heuristic,
            ),
            winner_score_breakdown=dict(best.score_breakdown),
            winner_diagnostics=list(best.diagnostics),
            winner_research_configuration=self._winner_research_configuration(
                data.configuration_data,
                source_row,
                best,
                best_scenario,
            ),
            status="RESEARCH_ONLY",
            timeframe=str(getattr(forex, "timeframe", "M1")),
            candles_loaded=sum(
                int(getattr(row, "received_candles", 0) or 0)
                for row in list(getattr(forex, "pairs", []) or [])
            ),
            source="MT5_RESEARCH_SNAPSHOT",
            message=(
                "Calibracao MT5 somente leitura. O resultado gera constantes "
                "para a heuristica online e nao autoriza operacao real."
            ),
        )

    def _mt5_research_scenario_ranking(
        self,
        rows: list[object],
        configuration: ConfigurationData | None,
    ) -> list[DashboardMT5ScenarioViewModel]:
        scenarios: list[DashboardMT5ScenarioViewModel] = []
        for row in rows:
            scenarios.extend(self._post_rollover_priority_scenarios_for_row(row))
            scenarios.extend(self._mt5_research_scenarios_for_row(row, configuration))
        return sorted(
            scenarios,
            key=lambda scenario: (
                0
                if str(scenario.alpha_id).upper() == POST_ROLLOVER_ALPHA_ID
                and str(scenario.status).upper() == "APROVADO"
                else 1,
                -float(scenario.score),
                str(scenario.pair),
                str(scenario.timeframe),
                str(scenario.model),
            ),
        )

    def _priority_event_summary(
        self,
        scenarios: list[DashboardMT5ScenarioViewModel],
    ) -> dict[str, str]:
        for scenario in scenarios:
            if str(scenario.alpha_id).upper() != POST_ROLLOVER_ALPHA_ID:
                continue
            parameters = dict(getattr(scenario, "parameters", {}) or {})
            return {
                "mode": str(parameters.get("event_mode") or "POST_ROLLOVER_ANALYSIS"),
                "type": str(parameters.get("event_type") or POST_ROLLOVER_EVENT),
                "context": str(parameters.get("context") or "NO_TRADE"),
                "reason": str(getattr(scenario, "reason", "N/D") or "N/D"),
            }
        return {
            "mode": "NORMAL_LAB_FLOW",
            "type": "NONE",
            "context": "NO_TRADE",
            "reason": "Nenhum evento pos-rollover prioritario ativo.",
        }

    def _post_rollover_priority_scenarios_for_row(
        self,
        row: object,
    ) -> list[DashboardMT5ScenarioViewModel]:
        time_context = self._mt5_scenario_time_context(
            row,
            include_live_server_rollover=True,
        )
        decision = self.post_rollover_analyzer.analyze(row, time_context)
        if decision.mode == "NORMAL_LAB_FLOW":
            return []
        return [self._post_rollover_scenario_from_decision(decision, time_context)]

    def _post_rollover_scenario_from_decision(
        self,
        decision: PostRolloverDecision,
        time_context: object,
    ) -> DashboardMT5ScenarioViewModel:
        approved = decision.status == "POST_ROLLOVER_TRADE_READY"
        return DashboardMT5ScenarioViewModel(
            alpha_id=decision.alpha_id,
            pair=decision.pair,
            timeframe=decision.timeframe,
            temporal_session=str(getattr(time_context, "session", "N/D")),
            temporal_session_label=str(getattr(time_context, "session_label", "N/D")),
            temporal_window_brt=str(getattr(time_context, "brt_window", "N/D")),
            temporal_hour_utc=getattr(time_context, "hour_utc", None),
            temporal_hour_brt=getattr(time_context, "hour_brt", None),
            temporal_weekday=str(getattr(time_context, "weekday", "UNKNOWN")),
            temporal_is_london_session=bool(getattr(time_context, "is_london_session", False)),
            temporal_is_new_york_session=bool(getattr(time_context, "is_new_york_session", False)),
            temporal_is_asia_session=bool(getattr(time_context, "is_asia_session", False)),
            temporal_is_overlap=bool(getattr(time_context, "is_london_new_york_overlap", False)),
            temporal_is_rollover=bool(getattr(time_context, "is_rollover_window", False)),
            temporal_is_friday_late=bool(getattr(time_context, "is_friday_late", False)),
            temporal_is_sunday_open=bool(getattr(time_context, "is_sunday_open", False)),
            temporal_is_off_hours=bool(getattr(time_context, "is_off_hours", False)),
            temporal_status=str(getattr(time_context, "temporal_status", "N/D")),
            temporal_blocked=bool(getattr(time_context, "temporal_blocked", False)),
            temporal_score_adjustment=0.0,
            temporal_reason=str(getattr(time_context, "temporal_reason", "N/D")),
            temporal_preferred_sessions=tuple(getattr(time_context, "preferred_sessions", ())),
            temporal_financial_centers=tuple(getattr(time_context, "financial_centers", ())),
            temporal_quality_note=str(getattr(time_context, "quality_note", "N/D")),
            model=POST_ROLLOVER_EVENT,
            parameters={
                "event_type": decision.event_type,
                "event_mode": decision.mode,
                "context": decision.context,
                "skip_reason": decision.skip_reason,
                "entry_price": str(decision.entry_price or ""),
                "stop": str(decision.stop or ""),
                "target": str(decision.target or ""),
                "rr": str(decision.risk_reward or 0.0),
                **decision.metrics,
            },
            score=decision.score,
            lab_confidence=decision.confidence,
            lab_confidence_sample_size=1 if approved else 0,
            lab_confidence_profit_factor=0.0,
            lab_confidence_expectancy=0.0,
            lab_confidence_max_drawdown=0.0,
            lab_confidence_source="POST_ROLLOVER_EVENT_ANALYSIS",
            ict_score=100.0 if approved else 0.0,
            ict_grade="A" if approved else "E",
            ict_status="EVENTO_PRIORITARIO_APROVADO" if approved else "EVENTO_PRIORITARIO_SKIP",
            ict_usage="Prioridade diaria pos-rollover." if approved else "Skip pos-rollover; segue fluxo normal.",
            ict_demo_allowed=approved,
            ict_minimum_filters_passed=approved,
            ict_rejection_reasons=() if approved else (decision.skip_reason,),
            ict_component_scores=dict(
                post_rollover_score=decision.score,
                post_rollover_confidence=decision.confidence,
            ),
            status="APROVADO" if approved else "REJEITADO",
            decision=decision.decision,
            reason=decision.reason,
        )

    def _best_mt5_scenarios_by_pair(
        self,
        scenarios: list[DashboardMT5ScenarioViewModel],
    ) -> list[DashboardMT5ScenarioViewModel]:
        best_by_market: dict[str, DashboardMT5ScenarioViewModel] = {}
        for scenario in scenarios:
            if self._mt5_research_only_parameters(
                dict(getattr(scenario, "parameters", {}) or {})
            ):
                continue
            key = scenario.pair.upper()
            current = best_by_market.get(key)
            if current is None or self._mt5_lab_target_rank(
                scenario,
            ) > self._mt5_lab_target_rank(current):
                best_by_market[key] = scenario
        return sorted(
            best_by_market.values(),
            key=lambda scenario: str(scenario.pair),
        )

    def _mt5_lab_target_rank(
        self,
        scenario: DashboardMT5ScenarioViewModel,
    ) -> tuple[
        bool,
        bool,
        bool,
        bool,
        bool,
        float,
        float,
        float,
        int,
        float,
        float,
    ]:
        lab_confidence = float(getattr(scenario, "lab_confidence", 0.0) or 0.0)
        score = float(getattr(scenario, "score", 0.0) or 0.0)
        sample_size = int(getattr(scenario, "lab_confidence_sample_size", 0) or 0)
        profit_factor = float(
            getattr(scenario, "lab_confidence_profit_factor", 0.0) or 0.0
        )
        expectancy = float(
            getattr(scenario, "lab_confidence_expectancy", 0.0) or 0.0
        )
        max_drawdown = float(
            getattr(scenario, "lab_confidence_max_drawdown", 0.0) or 0.0
        )
        meets_target = lab_confidence >= MT5_LAB_TARGET_CONFIDENCE
        sample_sufficient = (
            sample_size >= self.traderia_certification_engine.minimum_sample_size
        )
        positive_edge = profit_factor >= 1.30 and expectancy > 0.0
        return (
            str(getattr(scenario, "status", "")) == "APROVADO",
            bool(getattr(scenario, "ict_minimum_filters_passed", False)),
            sample_sufficient,
            positive_edge,
            meets_target,
            expectancy,
            profit_factor,
            lab_confidence,
            sample_size,
            -max_drawdown,
            score,
        )

    def _mt5_research_row_rank(
        self,
        row: object,
    ) -> tuple[bool, float, float, float, str]:
        score = float(getattr(row, "score", 0.0) or 0.0)
        confidence = float(getattr(row, "confidence", 0.0) or 0.0)
        return (
            str(getattr(row, "status", "")) == "APROVADO",
            confidence,
            score,
            float(getattr(row, "sample_size", 0) or 0),
            str(getattr(row, "timeframe", "") or ""),
        )

    def _ordered_mt5_research_pairs(self, rows: list[object]) -> list[str]:
        return sorted(
            {
                str(getattr(row, "pair", "") or "").upper()
                for row in rows
                if str(getattr(row, "pair", "") or "").strip()
            }
        )

    def _mt5_research_scenarios_for_row(
        self,
        row: object,
        configuration: ConfigurationData | None,
    ) -> list[DashboardMT5ScenarioViewModel]:
        if str(getattr(row, "status", "")).upper() != "OK":
            return []
        session_filter_enabled = bool(
            getattr(configuration, "forex_session_filter_enabled", True)
        )
        entry_scenarios: list[DashboardMT5ScenarioViewModel] = []
        for parameters in self._mt5_scenario_parameter_grid(
            configuration,
            expand_exits=False,
        ):
            model = parameters["modelo"]
            scenario = self._mt5_scenario_for_parameters(
                row,
                model,
                parameters,
                session_filter_enabled=session_filter_enabled,
            )
            entry_scenarios.append(scenario)

        ranked_entry_scenarios = sorted(
            entry_scenarios,
            key=self._mt5_lab_target_rank,
            reverse=True,
        )
        # A aprovacao de entrada do M1 pertence ao Lab e nao pode depender de uma
        # politica de saida que este replay nao executa. As Betas continuam sendo
        # tratadas pelo Position Manager depois que a posicao existe.
        return self._mt5_research_entry_finalists(ranked_entry_scenarios)

    def _mt5_research_entry_finalists(
        self,
        ranked_scenarios: list[DashboardMT5ScenarioViewModel],
    ) -> list[DashboardMT5ScenarioViewModel]:
        """Preserva diversidade de Alphas antes de testar gestao de saida."""
        selected: list[DashboardMT5ScenarioViewModel] = list(ranked_scenarios[:20])
        selected_keys = {
            (
                str(scenario.alpha_id),
                str(scenario.model),
                str(scenario.timeframe),
                tuple(sorted(dict(scenario.parameters).items())),
            )
            for scenario in selected
        }
        alpha_counts: dict[str, int] = {}
        for scenario in selected:
            alpha_counts[str(scenario.alpha_id).upper()] = (
                alpha_counts.get(str(scenario.alpha_id).upper(), 0) + 1
            )
        for scenario in ranked_scenarios:
            alpha_id = str(scenario.alpha_id).upper()
            if alpha_counts.get(alpha_id, 0) >= 2:
                continue
            key = (
                str(scenario.alpha_id),
                str(scenario.model),
                str(scenario.timeframe),
                tuple(sorted(dict(scenario.parameters).items())),
            )
            if key in selected_keys:
                continue
            selected.append(scenario)
            selected_keys.add(key)
            alpha_counts[alpha_id] = alpha_counts.get(alpha_id, 0) + 1
        return sorted(selected, key=self._mt5_lab_target_rank, reverse=True)

    def _mt5_scenario_parameter_grid(
        self,
        configuration: ConfigurationData | None,
        *,
        expand_exits: bool = True,
    ) -> list[dict[str, object]]:
        vol_low = float(
            getattr(configuration, "quantitative_score_volatility_low_threshold", 0.0001)
            or 0.0001
        )
        vol_high = float(
            getattr(
                configuration,
                "quantitative_score_volatility_high_threshold",
                0.0003,
            )
            or 0.0003
        )
        ema_pairs = (
            (9, 21),
            (20, 50),
            (50, 200),
            (20, 100),
        )
        rsi_pairs = ((30.0, 70.0), (35.0, 65.0), (40.0, 60.0))
        atr_values = (1.5, 2.0, 2.5)
        rr_values = (1.5, 2.0, 2.5, 3.0)
        momentum_values = (0.0, 0.0005)
        volatility_values = self._unique_floats((vol_low, vol_high))
        grid: list[dict[str, object]] = []
        for ema_short, ema_long in ema_pairs:
            for atr_stop_factor in atr_values:
                for rr in rr_values:
                    for momentum_threshold in momentum_values:
                        for volatility_threshold in volatility_values:
                            grid.append(
                                self._mt5_grid_parameters(
                                    "ALPHA001",
                                    "TREND_MOMENTUM",
                                    ema_short,
                                    ema_long,
                                    30.0,
                                    70.0,
                                    atr_stop_factor,
                                    rr,
                                    momentum_threshold,
                                    volatility_threshold,
                                )
                            )
        for ema_short, ema_long in ema_pairs:
            for atr_stop_factor in atr_values:
                for rr in rr_values:
                    for pullback_tolerance in (0.0005, 0.0015):
                        for adx_min in (20.0, 25.0):
                            grid.append(
                                self._mt5_grid_parameters(
                                    "ALPHA002",
                                    "TREND_PULLBACK",
                                    ema_short,
                                    ema_long,
                                    35.0,
                                    65.0,
                                    atr_stop_factor,
                                    rr,
                                    0.0,
                                    vol_low,
                                    pullback_tolerance=pullback_tolerance,
                                    adx_min=adx_min,
                                )
                            )
        for atr_stop_factor in atr_values:
            for rr in rr_values:
                for breakout_momentum in (0.0003, 0.0006):
                    for consolidation_volatility in volatility_values:
                        grid.append(
                            self._mt5_grid_parameters(
                                "ALPHA003",
                                "BREAKOUT_CONSOLIDATION",
                                20,
                                50,
                                30.0,
                                70.0,
                                atr_stop_factor,
                                rr,
                                breakout_momentum,
                                consolidation_volatility,
                            )
                        )
        for rsi_oversold, rsi_overbought in ((20.0, 80.0), (25.0, 75.0), (30.0, 70.0)):
            for atr_stop_factor in atr_values:
                for rr in rr_values:
                    grid.append(
                        self._mt5_grid_parameters(
                            "ALPHA004",
                            "RSI_REVERSAL",
                            9,
                            21,
                            rsi_oversold,
                            rsi_overbought,
                            atr_stop_factor,
                            rr,
                            0.0,
                            vol_low,
                        )
                    )
        for donchian_period in (20, 40, 55):
            for atr_stop_factor in atr_values:
                for rr in rr_values:
                    for momentum_threshold in momentum_values:
                        for breakout_buffer in (0.0001, 0.0003):
                            grid.append(
                                self._mt5_grid_parameters(
                                    "ALPHA005",
                                    "DONCHIAN_BREAKOUT",
                                    20,
                                    donchian_period,
                                    30.0,
                                    70.0,
                                    atr_stop_factor,
                                    rr,
                                    momentum_threshold,
                                    vol_low,
                                    breakout_buffer=breakout_buffer,
                                    donchian_period=donchian_period,
                                )
                            )
        for ema_short, ema_long in ema_pairs:
            for adx_min in (20.0, 25.0, 30.0):
                for atr_stop_factor in atr_values:
                    for momentum_threshold in momentum_values:
                        grid.append(
                            self._mt5_grid_parameters(
                                "ALPHA006",
                                "ADX_TREND_STRENGTH",
                                ema_short,
                                ema_long,
                                30.0,
                                70.0,
                                atr_stop_factor,
                                2.0,
                                momentum_threshold,
                                vol_low,
                                adx_min=adx_min,
                            )
                        )
        for ema_short, ema_long in ((9, 21), (20, 50)):
            for atr_stop_factor in atr_values:
                for rr in rr_values:
                    grid.append(
                        self._mt5_grid_parameters(
                            "ALPHA007",
                            "MACD_MOMENTUM_SHIFT",
                            ema_short,
                            ema_long,
                            30.0,
                            70.0,
                            atr_stop_factor,
                            rr,
                            0.0,
                            vol_low,
                        )
                    )
        for atr_stop_factor in atr_values:
            for rr in rr_values:
                for bollinger_width_threshold in (0.0004, 0.0008):
                    grid.append(
                        self._mt5_grid_parameters(
                            "ALPHA008",
                            "BOLLINGER_VOLATILITY_EXPANSION",
                            20,
                            50,
                            30.0,
                            70.0,
                            atr_stop_factor,
                            rr,
                            0.0003,
                            vol_low,
                            bollinger_width_threshold=bollinger_width_threshold,
                        )
                    )
        for ema_short, ema_long in ema_pairs:
            for atr_regime in ("LOW", "MEDIUM", "HIGH"):
                for atr_stop_factor in atr_values:
                    grid.append(
                        self._mt5_grid_parameters(
                            "ALPHA009",
                            "ATR_VOLATILITY_REGIME",
                            ema_short,
                            ema_long,
                            30.0,
                            70.0,
                            atr_stop_factor,
                            2.0,
                            0.0,
                            vol_low,
                            atr_regime=atr_regime,
                        )
                    )
        for donchian_period in (20, 40, 55):
            for atr_stop_factor in atr_values:
                for rr in rr_values:
                    grid.append(
                        self._mt5_grid_parameters(
                            "ALPHA010",
                            "DONCHIAN_STRUCTURE_BREAKOUT",
                            20,
                            donchian_period,
                            30.0,
                            70.0,
                            atr_stop_factor,
                            rr,
                            0.0003,
                            vol_low,
                            donchian_period=donchian_period,
                        )
                    )
        for rsi_oversold, rsi_overbought in rsi_pairs:
            for atr_stop_factor in atr_values:
                grid.append(
                    self._mt5_grid_parameters(
                        "ALPHA011",
                        "PIVOT_REJECTION",
                        20,
                        50,
                        rsi_oversold,
                        rsi_overbought,
                        atr_stop_factor,
                        2.0,
                        0.0,
                        vol_low,
                    )
                )
        for rsi_oversold, rsi_overbought in ((25.0, 75.0), (30.0, 70.0)):
            for z_threshold in (1.0, 1.5, 2.0):
                grid.append(
                    self._mt5_grid_parameters(
                        "ALPHA012",
                        "VWAP_MEAN_REVERSION",
                        20,
                        50,
                        rsi_oversold,
                        rsi_overbought,
                        2.0,
                        2.0,
                        0.0,
                        vol_low,
                        z_threshold=z_threshold,
                    )
                )
        for rsi_oversold, rsi_overbought in rsi_pairs:
            for atr_stop_factor in atr_values:
                grid.append(
                    self._mt5_grid_parameters(
                        "ALPHA013",
                        "SUPPORT_RESISTANCE_REACTION",
                        20,
                        50,
                        rsi_oversold,
                        rsi_overbought,
                        atr_stop_factor,
                        2.0,
                        0.0,
                        vol_low,
                    )
                )
        for ema_short, ema_long in ema_pairs:
            for momentum_threshold in momentum_values:
                grid.append(
                    self._mt5_grid_parameters(
                        "ALPHA014",
                        "MULTI_TIMEFRAME_ALIGNMENT",
                        ema_short,
                        ema_long,
                        30.0,
                        70.0,
                        2.0,
                        2.0,
                        momentum_threshold,
                        vol_low,
                    )
                )
        for volume_factor in (0.8, 1.0, 1.2):
            grid.append(
                self._mt5_grid_parameters(
                    "ALPHA015",
                    "LIQUIDITY_SPREAD_FILTER",
                    20,
                    50,
                    30.0,
                    70.0,
                    2.0,
                    2.0,
                    0.0,
                    vol_low,
                    volume_factor=volume_factor,
                )
            )
        for ema_short, ema_long in ((9, 21), (14, 50), (20, 50)):
            for atr_stop_factor in (1.5, 2.0, 2.5):
                for rr in (2.0, 2.5, 3.0):
                    for reversal_strength in (0.0003, 0.0006):
                        grid.append(
                            self._mt5_grid_parameters(
                                "ALPHA016",
                                "BETA002_REVERSAL_SIGNAL",
                                ema_short,
                                ema_long,
                                30.0,
                                70.0,
                                atr_stop_factor,
                                rr,
                                reversal_strength,
                                vol_low,
                                reversal_strength=reversal_strength,
                            )
                        )
        for rsi_oversold, rsi_overbought in ((25.0, 75.0), (30.0, 70.0)):
            for z_threshold in (1.5, 2.0, 2.5):
                for adx_max in (18.0, 22.0, 25.0):
                    for rr in (0.5, 0.75, 1.0):
                        grid.append(
                            self._mt5_grid_parameters(
                                "ALPHA017",
                                "MULTI_CURRENCY_GRID_MEAN_REVERSION",
                                20,
                                50,
                                rsi_oversold,
                                rsi_overbought,
                                2.5,
                                rr,
                                0.0,
                                vol_low,
                                z_threshold=z_threshold,
                                adx_max=adx_max,
                                band_width_atr_max=6.0,
                                research_only=True,
                            )
                        )
        if expand_exits:
            return self._mt5_expand_position_management_grid(grid)
        return grid

    def _mt5_expand_position_management_grid(
        self,
        base_grid: list[dict[str, object]],
    ) -> list[dict[str, object]]:
        return self._mt5_expand_beta_strategy_grid(
            self._mt5_expand_stop_management_grid(base_grid)
        )

    def _mt5_expand_stop_management_grid(
        self,
        base_grid: list[dict[str, object]],
    ) -> list[dict[str, object]]:
        expanded: list[dict[str, object]] = []
        for parameters in base_grid:
            atr_factor = str(parameters.get("atr_stop_factor", "2.0"))
            ema_long = str(parameters.get("ema_longa", "50"))
            for exit_parameters in self._mt5_exit_management_variants(
                atr_factor,
                ema_long,
            ):
                candidate = dict(parameters)
                candidate.update(exit_parameters)
                expanded.append(candidate)
        return expanded

    def _mt5_expand_beta_strategy_grid(
        self,
        base_grid: list[dict[str, object]],
    ) -> list[dict[str, object]]:
        expanded: list[dict[str, object]] = []
        for parameters in base_grid:
            beta_id = str(parameters.get("beta_id", "") or "").upper()
            if beta_id.startswith("BETA") and beta_id not in {"BETA001", "BETA002"}:
                expanded.append(dict(parameters))
                continue
            for beta_parameters in self._mt5_beta_strategy_variants():
                candidate = dict(parameters)
                candidate.update(beta_parameters)
                expanded.append(candidate)
        return expanded

    def _mt5_beta_strategy_variants(self) -> tuple[dict[str, object], ...]:
        return (
            {
                "beta_id": "BETA001",
                "beta_version": "LEGACY_CURRENT_EXIT",
                "beta_mode": "PROTECT_ONLY",
                "beta_reason": "Baseline legado: Position Manager preserva/protege sem analise M1 dedicada.",
            },
            {
                "beta_id": "BETA002",
                "beta_version": "M1_EMA14_MOMENTUM_VOLATILITY",
                "beta_mode": "ADAPTIVE_FULL_EXIT",
                "beta_reason": "Pesquisa pesada: gestao M1 por EMA14, momentum, volatilidade e saida total confirmada.",
            },
        )

    def _mt5_exit_management_variants(
        self,
        atr_factor: str,
        ema_long: str,
    ) -> tuple[dict[str, object], ...]:
        return (
            {
                "stop_management": "FIXED_STOP",
                "beta_id": "BETA003",
                "beta_version": "FIXED_STOP_MANAGER",
                "beta_mode": "FIXED_STOP_ONLY",
                "beta_reason": "Pesquisa de stop: manter stop inicial em R sem saida FULL.",
            },
            {
                "stop_management": "BREAK_EVEN",
                "break_even_trigger_rr": "1.0",
                "break_even_offset_pips": "0.0",
                "beta_id": "BETA004",
                "beta_version": "BREAK_EVEN_MANAGER",
                "beta_mode": "BREAK_EVEN_ONLY",
                "beta_reason": "Pesquisa de stop: proteger capital movendo stop para entrada sem saida FULL.",
            },
            {
                "stop_management": "ATR_TRAILING_STOP",
                "atr_trailing_factor": atr_factor,
                "atr_trailing_activation_rr": "1.0",
                "beta_id": "BETA005",
                "beta_version": "ATR_TRAILING_STOP_MANAGER",
                "beta_mode": "ATR_TRAILING_ONLY",
                "beta_reason": "Pesquisa de stop: acompanhar preco com trailing por ATR sem saida FULL.",
            },
            {
                "stop_management": "CHANDELIER_EXIT",
                "chandelier_period": "22",
                "chandelier_atr_factor": atr_factor,
                "beta_id": "BETA006",
                "beta_version": "CHANDELIER_STOP_MANAGER",
                "beta_mode": "CHANDELIER_ONLY",
                "beta_reason": "Pesquisa de stop: seguir maxima/minima por Chandelier sem saida FULL.",
            },
            {
                "stop_management": "PARABOLIC_SAR",
                "sar_step": "0.02",
                "sar_max_step": "0.20",
                "beta_id": "BETA007",
                "beta_version": "PARABOLIC_SAR_MANAGER",
                "beta_mode": "PARABOLIC_SAR_ONLY",
                "beta_reason": "Pesquisa de stop: seguir Parabolic SAR sem saida FULL.",
            },
            {
                "stop_management": "DONCHIAN_CHANNEL_STOP",
                "donchian_stop_period": "20",
                "beta_id": "BETA008",
                "beta_version": "DONCHIAN_STOP_MANAGER",
                "beta_mode": "DONCHIAN_STOP_ONLY",
                "beta_reason": "Pesquisa de stop: usar canal Donchian como protecao sem saida FULL.",
            },
            {
                "stop_management": "MOVING_AVERAGE_EXIT",
                "exit_ma_period": ema_long,
                "exit_ma_type": "EMA",
                "beta_id": "BETA009",
                "beta_version": "MOVING_AVERAGE_STOP_MANAGER",
                "beta_mode": "MA_STOP_ONLY",
                "beta_reason": "Pesquisa de stop: acompanhar media movel sem saida FULL.",
            },
            {
                "stop_management": "TIME_STOP",
                "max_bars_in_trade": "12",
                "max_minutes_in_trade": "720",
                "beta_id": "BETA010",
                "beta_version": "TIME_STOP_MANAGER",
                "beta_mode": "TIME_STOP_ONLY",
                "beta_reason": "Pesquisa de stop: limitar tempo maximo de permanencia sem saida FULL.",
            },
            {
                "stop_management": "VOLATILITY_STOP",
                "volatility_window": "20",
                "volatility_multiplier": atr_factor,
                "beta_id": "BETA011",
                "beta_version": "VOLATILITY_STOP_MANAGER",
                "beta_mode": "VOLATILITY_STOP_ONLY",
                "beta_reason": "Pesquisa de stop: adaptar protecao ao regime de volatilidade sem saida FULL.",
            },
        )

    def _mt5_grid_parameters(
        self,
        alpha_id: str,
        model: str,
        ema_short: int,
        ema_long: int,
        rsi_oversold: float,
        rsi_overbought: float,
        atr_stop_factor: float,
        rr: float,
        momentum_threshold: float,
        volatility_threshold: float,
        **extras: object,
    ) -> dict[str, object]:
        parameters: dict[str, object] = {
            "alpha": alpha_id,
            "modelo": model,
            "ema_curta": ema_short,
            "ema_longa": ema_long,
            "rsi_sobrevenda": rsi_oversold,
            "rsi_sobrecompra": rsi_overbought,
            "atr_stop_factor": atr_stop_factor,
            "rr": rr,
            "momentum_threshold": momentum_threshold,
            "volatility_threshold": volatility_threshold,
            "exit_model": "INITIAL_RISK_PLAN",
        }
        parameters.update(extras)
        return parameters

    def _mt5_alpha_library(self) -> dict[str, str]:
        return {
            "ALPHA001": "Trend Momentum",
            "ALPHA002": "Trend Pullback",
            "ALPHA003": "Breakout de Consolidacao",
            "ALPHA004": "RSI Reversal",
            "ALPHA005": "Donchian Breakout",
            "ALPHA006": "ADX Trend Strength",
            "ALPHA007": "MACD Momentum Shift",
            "ALPHA008": "Bollinger Volatility Expansion",
            "ALPHA009": "ATR Volatility Regime",
            "ALPHA010": "Donchian Structure Breakout",
            "ALPHA011": "Pivot Rejection",
            "ALPHA012": "VWAP Mean Reversion",
            "ALPHA013": "Support Resistance Reaction",
            "ALPHA014": "Multi-Timeframe Alignment",
            "ALPHA015": "Liquidity Spread Filter",
            "ALPHA016": "BETA002 Reversal Signal",
            "ALPHA017": "Multi-Currency Grid Mean Reversion",
        }

    def _mt5_alpha_definitions(self) -> dict[str, dict[str, object]]:
        return {
            "ALPHA001": {
                "hypothesis": "Continuidade em tendencia com momentum e volatilidade suficientes.",
                "indicators": ("EMA", "RSI", "ATR stop", "Momentum", "Volatilidade", "RR"),
            },
            "ALPHA002": {
                "hypothesis": "Pullback em tendencia estabelecida pode continuar o movimento.",
                "indicators": ("EMA", "ADX", "RSI", "ATR stop", "RR"),
            },
            "ALPHA003": {
                "hypothesis": "Consolidacao com momentum pode iniciar rompimento.",
                "indicators": ("ATR", "Momentum", "Volatilidade", "RR"),
            },
            "ALPHA004": {
                "hypothesis": "RSI extremo pode antecipar reversao curta.",
                "indicators": ("RSI", "ATR stop", "RR"),
            },
            "ALPHA005": {
                "hypothesis": "Rompimento de canal Donchian pode gerar continuacao.",
                "indicators": ("Donchian", "Momentum", "ATR stop", "RR"),
            },
            "ALPHA006": {
                "hypothesis": "Tendencias com ADX alto tem maior chance de continuacao.",
                "indicators": ("EMA", "ADX", "ATR", "Momentum"),
            },
            "ALPHA007": {
                "hypothesis": "Mudanca de momentum via MACD pode antecipar continuacao ou reversao curta.",
                "indicators": ("MACD", "MACD Signal", "EMA", "ATR"),
            },
            "ALPHA008": {
                "hypothesis": "Compressao de Bollinger seguida de expansao gera rompimentos.",
                "indicators": ("Bollinger Bands", "ATR", "Momentum", "Tick Volume"),
            },
            "ALPHA009": {
                "hypothesis": "Certas estrategias funcionam melhor em regimes de ATR alto, medio ou baixo.",
                "indicators": ("ATR real", "ATR medio", "Volatilidade", "EMA"),
            },
            "ALPHA010": {
                "hypothesis": "Rompimento de maxima/minima estrutural relevante gera continuacao.",
                "indicators": ("Donchian", "Swing High", "Swing Low", "ATR", "Momentum"),
            },
            "ALPHA011": {
                "hypothesis": "Rejeicoes em pivos podem gerar reversao ou continuacao.",
                "indicators": ("Pivot", "RSI", "ATR", "Candle structure"),
            },
            "ALPHA012": {
                "hypothesis": "Distancia excessiva da VWAP pode gerar reversao a media.",
                "indicators": ("VWAP", "Z-Score", "RSI", "ATR"),
            },
            "ALPHA013": {
                "hypothesis": "Preco perto de suporte/resistencia relevante altera a probabilidade de entrada.",
                "indicators": ("Suporte", "Resistencia", "Swing High", "Swing Low", "RSI", "ATR"),
            },
            "ALPHA014": {
                "hypothesis": "Sinais alinhados em multiplos timeframes tem maior qualidade.",
                "indicators": ("EMA", "Trend", "Momentum", "Timeframe ativo"),
            },
            "ALPHA015": {
                "hypothesis": "Sinais com spread baixo e tick volume suficiente tem execucao mais confiavel.",
                "indicators": ("Spread", "Spread medio", "Tick Volume", "Tick Volume medio"),
            },
            "ALPHA016": {
                "hypothesis": "Leitura semelhante ao BETA002 contra o fluxo anterior pode virar entrada de reversao.",
                "indicators": ("EMA", "Momentum", "Volatilidade", "ATR", "Candle fechado"),
            },
            "ALPHA017": {
                "hypothesis": "Extremos estatisticos em mercado sem tendencia podem retornar a media; exposicao em grade permanece fora do runtime.",
                "indicators": ("Bollinger Bands", "Z-Score", "RSI", "ADX", "ATR"),
            },
        }

    def _mt5_alpha_name(self, alpha_id: str) -> str:
        return self._mt5_alpha_library().get(str(alpha_id).upper(), "N/D")

    def _mt5_alpha_hypothesis(self, alpha_id: str) -> str:
        definition = self._mt5_alpha_definitions().get(str(alpha_id).upper(), {})
        return str(definition.get("hypothesis", "N/D"))

    def _mt5_alpha_used_indicators(self, alpha_id: str) -> tuple[str, ...]:
        definition = self._mt5_alpha_definitions().get(str(alpha_id).upper(), {})
        return tuple(str(item) for item in definition.get("indicators", ()))

    def _unique_numbers(self, values: tuple[int, ...]) -> tuple[int, ...]:
        return tuple(dict.fromkeys(int(value) for value in values))

    def _unique_floats(self, values: tuple[float, ...]) -> tuple[float, ...]:
        return tuple(dict.fromkeys(float(value) for value in values))

    def _mt5_scenario_for_parameters(
        self,
        row: object,
        model: str,
        parameters: dict[str, object],
        *,
        session_filter_enabled: bool | None = None,
    ) -> DashboardMT5ScenarioViewModel:
        candidate_row = row
        current_candles = self._latest_mt5_forex_candles(
            str(getattr(row, "pair", "")),
            str(getattr(row, "timeframe", "")),
        )
        if current_candles:
            snapshots = self._mt5_scenario_snapshots(row, current_candles, 2)
            if snapshots and snapshots[-1] is not None:
                candidate_row = snapshots[-1]
        candidate = self._mt5_parameterized_candidate(
            candidate_row,
            model,
            parameters,
        )
        research_only = self._mt5_research_only_parameters(parameters)
        time_context = self._mt5_scenario_time_context(row)
        if session_filter_enabled is None:
            configuration = self.configuration_service.get_configuration_data()
            session_filter_enabled = bool(
                getattr(configuration, "forex_session_filter_enabled", True)
            )
        temporal_blocked = bool(getattr(time_context, "temporal_blocked", False))
        temporal_blocking_enabled = bool(
            temporal_blocked and session_filter_enabled
        )
        raw_score = min(
            1.0,
            float(candidate["score"])
            + self._exit_management_score_adjustment(candidate_row, parameters)
            + self._beta_strategy_score_adjustment(candidate_row, parameters),
        )
        score = self._time_adjusted_scenario_score(
            raw_score,
            time_context,
            session_filter_enabled=session_filter_enabled,
        )
        status = (
            "REJEITADO"
            if temporal_blocking_enabled
            else "APROVADO"
            if score >= 0.55
            else "REJEITADO"
        )
        decision = (
            "WAIT"
            if temporal_blocking_enabled or research_only
            else str(candidate["decision"])
        )
        reason = str(candidate["reason"])
        if time_context.temporal_reason:
            reason = f"{reason} | Tempo: {time_context.temporal_reason}"
        if not session_filter_enabled and bool(
            getattr(time_context, "temporal_blocked", False)
        ):
            reason = f"{reason} | Filtro de sessao ignorado pela configuracao."
        evidence = self._mt5_scenario_evidence_for_candidate(
            row,
            model,
            parameters,
            decision,
            score,
            temporal_blocking_enabled=temporal_blocking_enabled,
        )
        lab_confidence = evidence.win_rate
        certification = self._mt5_research_certification_from_evidence(evidence)
        status = "APROVADO" if certification.demo_allowed else "REJEITADO"
        if certification.rejection_reasons:
            reason = (
                f"{reason} | Evidencia historica: "
                + "; ".join(certification.rejection_reasons)
            )
        research_only_reason = (
            "Configuracao RESEARCH_ONLY: participa apenas do ranking de "
            "pesquisa e nao pode gerar setup, Trade Plan ou ordem Demo."
        )
        if research_only:
            status = "RESEARCH_ONLY"
            decision = "WAIT"
            reason = f"{reason} | {research_only_reason}"
        ict_rejection_reasons = tuple(certification.rejection_reasons)
        if research_only:
            ict_rejection_reasons = tuple(
                dict.fromkeys((*ict_rejection_reasons, research_only_reason))
            )
        return DashboardMT5ScenarioViewModel(
            alpha_id=str(parameters.get("alpha", "ALPHA001")).upper(),
            pair=str(getattr(row, "pair", "N/D")),
            timeframe=str(getattr(row, "timeframe", "M1")),
            temporal_session=time_context.session,
            temporal_session_label=time_context.session_label,
            temporal_window_brt=time_context.brt_window,
            temporal_hour_utc=time_context.hour_utc,
            temporal_hour_brt=time_context.hour_brt,
            temporal_weekday=time_context.weekday,
            temporal_is_london_session=time_context.is_london_session,
            temporal_is_new_york_session=time_context.is_new_york_session,
            temporal_is_asia_session=time_context.is_asia_session,
            temporal_is_overlap=time_context.is_london_new_york_overlap,
            temporal_is_rollover=time_context.is_rollover_window,
            temporal_is_friday_late=time_context.is_friday_late,
            temporal_is_sunday_open=time_context.is_sunday_open,
            temporal_is_off_hours=time_context.is_off_hours,
            temporal_status=time_context.temporal_status,
            temporal_blocked=temporal_blocking_enabled,
            temporal_score_adjustment=time_context.temporal_score_adjustment,
            temporal_reason=time_context.temporal_reason,
            temporal_preferred_sessions=time_context.preferred_sessions,
            temporal_financial_centers=time_context.financial_centers,
            temporal_quality_note=time_context.quality_note,
            model=model,
            parameters={
                str(key): str(value)
                for key, value in parameters.items()
                if key != "modelo"
            },
            beta_id=str(parameters.get("beta_id", "BETA001") or "BETA001"),
            beta_version=str(parameters.get("beta_version", "BETA v1") or "BETA v1"),
            beta_mode=str(
                parameters.get("beta_mode", "PROTECT_ONLY") or "PROTECT_ONLY"
            ),
            beta_score_adjustment=self._beta_strategy_score_adjustment(
                row,
                parameters,
            ),
            beta_reason=str(
                parameters.get(
                    "beta_reason",
                    "Position Manager administra a saida apos a entrada.",
                )
                or "Position Manager administra a saida apos a entrada."
            ),
            score=score,
            lab_confidence=lab_confidence,
            lab_confidence_sample_size=evidence.sample_size,
            lab_confidence_profit_factor=evidence.profit_factor,
            lab_confidence_expectancy=evidence.avg_return,
            lab_confidence_max_drawdown=evidence.max_drawdown,
            lab_confidence_source=evidence.source,
            lab_discrimination_summary=evidence.discrimination_summary,
            lab_discrimination_metrics=evidence.discrimination_metrics,
            ict_score=certification.ict_score,
            ict_grade=certification.grade,
            ict_status=("RESEARCH_ONLY" if research_only else certification.status),
            ict_usage=(
                "Somente ranking de pesquisa; promocao operacional obrigatoria."
                if research_only
                else certification.usage
            ),
            ict_demo_allowed=(False if research_only else certification.demo_allowed),
            ict_minimum_filters_passed=(
                False if research_only else certification.minimum_filters_passed
            ),
            ict_rejection_reasons=ict_rejection_reasons,
            ict_component_scores=certification.component_scores,
            status=status,
            decision=decision,
            reason=reason,
        )

    def _mt5_scenario_evidence_for_candidate(
        self,
        row: object,
        model: str,
        parameters: dict[str, object],
        decision: str,
        score: float,
        *,
        temporal_blocking_enabled: bool = False,
    ) -> MT5ScenarioHistoricalEvidence:
        """Avalia o setup no historico, independentemente do sinal do ultimo candle."""
        del decision, score, temporal_blocking_enabled
        return self._mt5_scenario_historical_evidence(
            row,
            model,
            parameters,
            "HISTORICAL_REPLAY",
        )

    def _mt5_server_timestamp(self, symbol: str = "EURUSD") -> str:
        """Le horario do servidor MT5 por provider quando disponivel."""
        now = time.monotonic()
        cache_ttl = self._positive_float(
            os.getenv("TRADERIA_MT5_SERVER_TIME_CACHE_SECONDS", "2"),
            2.0,
        )
        if (
            self.mt5_server_timestamp_cache_started > 0.0
            and now - self.mt5_server_timestamp_cache_started < cache_ttl
            and self.mt5_server_timestamp_cache_value != "N/D"
        ):
            return self.mt5_server_timestamp_cache_value
        provider = getattr(self.mt5_market_data_service, "provider", None)
        get_server_time = getattr(provider, "get_server_time", None)
        if not callable(get_server_time):
            return "N/D"
        try:
            value = str(get_server_time(symbol) or "N/D")
        except (OSError, RuntimeError, ValueError, TypeError):
            value = "N/D"
        if value != "N/D":
            object.__setattr__(self, "mt5_server_timestamp_cache_value", value)
            object.__setattr__(self, "mt5_server_timestamp_cache_started", now)
        elif self.mt5_server_timestamp_cache_value != "N/D":
            try:
                cached = datetime.fromisoformat(
                    self.mt5_server_timestamp_cache_value.replace("Z", "+00:00")
                )
                elapsed = max(0.0, now - self.mt5_server_timestamp_cache_started)
                value = (cached + timedelta(seconds=elapsed)).isoformat()
            except (TypeError, ValueError):
                value = "N/D"
        return value

    def _mt5_scenario_time_context(
        self,
        row: object,
        *,
        include_live_server_rollover: bool = False,
    ) -> object:
        pair = str(getattr(row, "pair", "N/D") or "N/D").upper()
        timeframe = str(getattr(row, "timeframe", "N/D") or "N/D").upper()
        candle_time = str(getattr(row, "last_candle_time", "N/D") or "N/D")
        server_timestamp = (
            self._mt5_server_timestamp(pair)
            if include_live_server_rollover
            else "HISTORICAL_CONTEXT"
        )
        key = (pair, timeframe, candle_time, server_timestamp)
        cached = self.mt5_scenario_time_context_cache.get(key)
        if cached is not None:
            return cached
        context = self.forex_time_layer.classify(
            pair,
            candle_time,
            server_timestamp=(
                server_timestamp if include_live_server_rollover else None
            ),
            allow_static_rollover=not include_live_server_rollover,
        )
        self.mt5_scenario_time_context_cache[key] = context
        return context

    def _exit_management_score_adjustment(
        self,
        row: object,
        parameters: dict[str, object],
    ) -> float:
        policy = str(parameters.get("stop_management", "FIXED_STOP")).upper()
        volatility = abs(float(getattr(row, "volatility", 0.0) or 0.0))
        trend = str(getattr(row, "trend", "INDEFINIDA")).upper()
        momentum = abs(float(getattr(row, "momentum", 0.0) or 0.0))
        trending = trend in {"ALTA", "BAIXA"} and momentum > 0.0
        if policy == "ATR_TRAILING_STOP":
            return 0.035 if volatility >= 0.0003 else 0.025
        if policy == "CHANDELIER_EXIT":
            return 0.035 if trending else 0.015
        if policy == "PARABOLIC_SAR":
            return 0.030 if trending and volatility >= 0.0003 else 0.010
        if policy == "DONCHIAN_CHANNEL_STOP":
            return 0.030 if trending else 0.012
        if policy == "BREAK_EVEN":
            return 0.030 if volatility <= 0.0003 else 0.018
        if policy == "VOLATILITY_STOP":
            return 0.030 if volatility >= 0.0004 else 0.012
        if policy == "MOVING_AVERAGE_EXIT":
            return 0.022 if trending else 0.010
        if policy == "TIME_STOP":
            return 0.018
        return 0.0

    def _beta_strategy_score_adjustment(
        self,
        row: object,
        parameters: dict[str, object],
    ) -> float:
        beta_id = str(parameters.get("beta_id", "BETA001")).upper()
        if beta_id != "BETA002":
            return 0.0
        timeframe = str(getattr(row, "timeframe", "") or "").upper()
        trend = str(getattr(row, "trend", "INDEFINIDA")).upper()
        momentum = abs(float(getattr(row, "momentum", 0.0) or 0.0))
        volatility = abs(float(getattr(row, "volatility", 0.0) or 0.0))
        policy = str(parameters.get("stop_management", "FIXED_STOP")).upper()
        adjustment = 0.0
        if timeframe == "M1":
            adjustment += 0.020
        if trend in {"ALTA", "BAIXA"} and momentum > 0.0:
            adjustment += 0.012
        if 0.00015 <= volatility <= 0.0006:
            adjustment += 0.010
        if policy in {"ATR_TRAILING_STOP", "BREAK_EVEN", "FIXED_STOP"}:
            adjustment += 0.008
        return min(adjustment, 0.05)

    def _time_adjusted_scenario_score(
        self,
        score: float,
        time_context: object,
        *,
        session_filter_enabled: bool = True,
    ) -> float:
        if session_filter_enabled and bool(getattr(time_context, "temporal_blocked", False)):
            return 0.0
        if score <= 0.0:
            return 0.0
        if not session_filter_enabled and bool(
            getattr(time_context, "temporal_blocked", False)
        ):
            return max(0.0, min(score, 1.0))
        adjustment = float(getattr(time_context, "temporal_score_adjustment", 0.0) or 0.0)
        return max(0.0, min(score + adjustment, 1.0))

    def _mt5_row_lab_confidence(self, row: object) -> float:
        sample_size = int(getattr(row, "sample_size", 0) or 0)
        if sample_size <= 0:
            return 0.0
        return max(0.0, min(float(getattr(row, "win_rate", 0.0) or 0.0), 1.0))

    def _mt5_scenario_historical_evidence(
        self,
        row: object,
        model: str,
        parameters: dict[str, object],
        current_decision: str,
    ) -> MT5ScenarioHistoricalEvidence:
        del current_decision
        candles = self._latest_mt5_forex_candles(
            str(getattr(row, "pair", "")),
            str(getattr(row, "timeframe", "")),
        )
        if not candles:
            return MT5ScenarioHistoricalEvidence(source="SCENARIO_NO_CANDLES")
        minimum = self._scenario_evidence_minimum_candles(model, parameters)
        if len(candles) <= minimum:
            return MT5ScenarioHistoricalEvidence(source="SCENARIO_INSUFFICIENT_CANDLES")
        market_key = self._mt5_scenario_market_cache_key(row, candles)
        evidence_key = (
            market_key,
            str(model or "").upper(),
            self._mt5_scenario_parameter_cache_key(parameters),
        )
        cached = self.mt5_scenario_evidence_cache.get(evidence_key)
        if cached is not None:
            return cached

        returns: list[float] = []
        discrimination_events: list[dict[str, bool]] = []
        last_exit_index = -1
        for index, candidate_decision, snapshot in self._mt5_scenario_entry_triggers(
            row,
            candles,
            model,
            parameters,
            minimum,
        ):
            if index <= last_exit_index:
                continue
            outcome, exit_index = self._mt5_initial_plan_replay_outcome(
                candles,
                index,
                candidate_decision,
                snapshot,
                parameters,
            )
            if outcome is None:
                break
            returns.append(outcome)
            discrimination_events.append(
                self._scenario_discrimination_event(
                    candles,
                    index,
                    candidate_decision,
                    outcome,
                    cache_namespace=market_key,
                )
            )
            last_exit_index = exit_index
        evidence = self._mt5_scenario_evidence_from_returns(
            returns,
            discrimination_events,
            source="SCENARIO_TRADE_PLAN_REPLAY_V2",
        )
        self.mt5_scenario_evidence_cache[evidence_key] = evidence
        return evidence

    def _mt5_scenario_market_cache_key(
        self,
        row: object,
        candles: list[object],
    ) -> tuple[object, ...]:
        first = candles[0] if candles else None
        last = candles[-1] if candles else None
        return (
            str(getattr(row, "pair", "") or "").upper(),
            str(getattr(row, "timeframe", "") or "").upper(),
            len(candles),
            str(getattr(first, "data", "") or ""),
            str(getattr(last, "data", "") or ""),
            float(getattr(last, "fechamento", 0.0) or 0.0),
        )

    def _mt5_scenario_parameter_cache_key(
        self,
        parameters: dict[str, object],
        *,
        entry_only: bool = False,
    ) -> tuple[tuple[str, str], ...]:
        entry_keys = {
            "adx_min",
            "adx_max",
            "alpha",
            "atr_regime",
            "band_width_atr_max",
            "bollinger_width_threshold",
            "breakout_buffer",
            "donchian_period",
            "ema_curta",
            "ema_longa",
            "modelo",
            "momentum_threshold",
            "pullback_tolerance",
            "reversal_strength",
            "rsi_sobrecompra",
            "rsi_sobrevenda",
            "volatility_threshold",
            "volume_factor",
            "z_threshold",
        }
        allowed = set(entry_keys)
        if not entry_only:
            allowed.update({"rr", "atr_stop_factor"})
        return tuple(
            sorted(
                (str(key), str(value))
                for key, value in parameters.items()
                if key in allowed
            )
        )

    def _mt5_scenario_snapshots(
        self,
        row: object,
        candles: list[object],
        minimum: int,
    ) -> list[object]:
        market_key = self._mt5_scenario_market_cache_key(row, candles)
        cached = self.mt5_scenario_snapshot_cache.get(market_key)
        if cached is not None:
            return cached
        try:
            lookback = max(
                int(os.getenv("TRADERIA_MT5_LAB_REPLAY_LOOKBACK", "500")),
                250,
            )
        except ValueError:
            lookback = 500
        snapshots: list[object] = [None] * len(candles)
        for index in range(1 if len(candles) > 1 else 0, len(candles)):
            start = max(0, index - lookback + 1)
            snapshots[index] = self._theoretical_entry_snapshot(
                row,
                candles[start : index + 1],
            )
        self.mt5_scenario_snapshot_cache[market_key] = snapshots
        return snapshots

    def _mt5_scenario_entry_triggers(
        self,
        row: object,
        candles: list[object],
        model: str,
        parameters: dict[str, object],
        minimum: int,
    ) -> list[tuple[int, str, object]]:
        market_key = self._mt5_scenario_market_cache_key(row, candles)
        trigger_key = (
            market_key,
            str(model or "").upper(),
            self._mt5_scenario_parameter_cache_key(parameters, entry_only=True),
        )
        cached = self.mt5_scenario_trigger_cache.get(trigger_key)
        if cached is not None:
            return cached
        snapshots = self._mt5_scenario_snapshots(row, candles, minimum)
        previous_decision = "WAIT"
        triggers: list[tuple[int, str, object]] = []
        for index in range(max(minimum - 1, 0), len(candles)):
            snapshot = snapshots[index]
            if snapshot is None:
                continue
            candidate = self._mt5_parameterized_candidate(snapshot, model, parameters)
            decision = str(candidate.get("decision", "WAIT") or "WAIT").upper()
            if previous_decision == "WAIT" and decision in {"BUY", "SELL"}:
                triggers.append((index, decision, snapshot))
            previous_decision = decision
        self.mt5_scenario_trigger_cache[trigger_key] = triggers
        return triggers

    def _mt5_initial_plan_replay_outcome(
        self,
        candles: list[object],
        entry_index: int,
        direction: str,
        snapshot: object,
        parameters: dict[str, object],
    ) -> tuple[float | None, int]:
        trade = self._mt5_initial_plan_replay_trade(
            candles,
            entry_index,
            direction,
            snapshot,
            parameters,
        )
        if trade is None:
            return None, len(candles) - 1 if candles else entry_index
        return trade.return_fraction, trade.exit_index

    def _mt5_initial_plan_replay_trade(
        self,
        candles: list[object],
        entry_index: int,
        direction: str,
        snapshot: object,
        parameters: dict[str, object],
    ) -> DashboardMT5LabReplayTradeViewModel | None:
        """ReconstrÃ³i uma operaÃ§Ã£o fechada pelo plano inicial do Lab."""
        if entry_index < 0 or entry_index >= len(candles):
            return None
        entry = float(getattr(candles[entry_index], "fechamento", 0.0) or 0.0)
        if entry <= 0.0:
            return None
        try:
            stop_multiplier = max(float(parameters.get("atr_stop_factor", 2.0) or 2.0), 0.0)
            risk_reward = max(float(parameters.get("rr", 0.0) or 0.0), 0.0)
        except (TypeError, ValueError):
            return None
        if stop_multiplier <= 0.0 or risk_reward <= 0.0:
            return None
        atr = max(float(getattr(snapshot, "atr", 0.0) or 0.0), 0.0)
        minimum_percent = float(
            self.mt5_research_trade_plan_engine.configuration.minimum_distance_percent
        )
        distance = max(atr * stop_multiplier, abs(entry) * minimum_percent)
        if distance <= 0.0:
            return None
        normalized_direction = str(direction or "").upper()
        if normalized_direction == "BUY":
            stop = entry - distance
            target = entry + distance * risk_reward
        elif normalized_direction == "SELL":
            stop = entry + distance
            target = entry - distance * risk_reward
        else:
            return None
        risk_fraction = distance / abs(entry)
        for index in range(entry_index + 1, len(candles)):
            candle = candles[index]
            high = float(getattr(candle, "maxima", 0.0) or 0.0)
            low = float(getattr(candle, "minima", 0.0) or 0.0)
            if normalized_direction == "BUY":
                stop_hit = low <= stop
                target_hit = high >= target
            else:
                stop_hit = high >= stop
                target_hit = low <= target
            if stop_hit:
                return DashboardMT5LabReplayTradeViewModel(
                    entry_index=entry_index,
                    exit_index=index,
                    entry_time=str(getattr(candles[entry_index], "data", "N/D")),
                    exit_time=str(getattr(candle, "data", "N/D")),
                    direction=normalized_direction,
                    entry_price=entry,
                    initial_stop=stop,
                    target=target,
                    exit_price=stop,
                    outcome="LOSS",
                    return_fraction=-risk_fraction,
                    r_multiple=-1.0,
                    bars_held=index - entry_index,
                )
            if target_hit:
                return DashboardMT5LabReplayTradeViewModel(
                    entry_index=entry_index,
                    exit_index=index,
                    entry_time=str(getattr(candles[entry_index], "data", "N/D")),
                    exit_time=str(getattr(candle, "data", "N/D")),
                    direction=normalized_direction,
                    entry_price=entry,
                    initial_stop=stop,
                    target=target,
                    exit_price=target,
                    outcome="WIN",
                    return_fraction=risk_fraction * risk_reward,
                    r_multiple=risk_reward,
                    bars_held=index - entry_index,
                )
        return None

    def _clear_mt5_scenario_caches(self, pair: str = "") -> None:
        pair_key = str(pair or "").upper()
        if not pair_key:
            self.mt5_scenario_snapshot_cache.clear()
            self.mt5_scenario_trigger_cache.clear()
            self.mt5_scenario_evidence_cache.clear()
            self.mt5_scenario_discrimination_cache.clear()
            self.mt5_scenario_time_context_cache.clear()
            return
        for cache in (
            self.mt5_scenario_snapshot_cache,
            self.mt5_scenario_trigger_cache,
            self.mt5_scenario_evidence_cache,
            self.mt5_scenario_discrimination_cache,
        ):
            for key in list(cache):
                market_key = key if cache is self.mt5_scenario_snapshot_cache else key[0]
                if market_key and str(market_key[0]).upper() == pair_key:
                    cache.pop(key, None)
        for key in list(self.mt5_scenario_time_context_cache):
            if str(key[0]).upper() == pair_key:
                self.mt5_scenario_time_context_cache.pop(key, None)

    def _exit_adjusted_scenario_return(
        self,
        directional_return: float,
        parameters: dict[str, object],
    ) -> float:
        policy = str(parameters.get("stop_management", "FIXED_STOP")).upper()
        beta_id = str(parameters.get("beta_id", "BETA001")).upper()
        if directional_return == 0.0:
            return 0.0
        if directional_return > 0.0:
            capture = {
                "FIXED_STOP": 1.00,
                "ATR_TRAILING_STOP": 0.92,
                "BREAK_EVEN": 0.70,
                "CHANDELIER_EXIT": 0.88,
                "PARABOLIC_SAR": 0.78,
                "DONCHIAN_CHANNEL_STOP": 0.84,
                "MOVING_AVERAGE_EXIT": 0.82,
                "TIME_STOP": 0.76,
                "VOLATILITY_STOP": 0.90,
            }.get(policy, 1.0)
            if beta_id == "BETA002":
                capture = min(1.0, capture + 0.03)
            return directional_return * capture

        loss_factor = {
            "FIXED_STOP": 1.00,
            "ATR_TRAILING_STOP": 0.74,
            "BREAK_EVEN": 0.48,
            "CHANDELIER_EXIT": 0.70,
            "PARABOLIC_SAR": 0.66,
            "DONCHIAN_CHANNEL_STOP": 0.82,
            "MOVING_AVERAGE_EXIT": 0.86,
            "TIME_STOP": 0.94,
            "VOLATILITY_STOP": 0.72,
        }.get(policy, 1.0)
        if beta_id == "BETA002":
            loss_factor = max(0.42, loss_factor - 0.08)
        return directional_return * loss_factor

    def _scenario_evidence_minimum_candles(
        self,
        model: str,
        parameters: dict[str, object],
    ) -> int:
        base = self._theoretical_entry_minimum_candles(model)
        numeric_values = []
        for key in ("ema_curta", "ema_longa", "donchian_period"):
            try:
                numeric_values.append(int(float(parameters.get(key, 0) or 0)))
            except (TypeError, ValueError):
                continue
        return max([base, *numeric_values, 2])

    def _scenario_evidence_indexes(
        self,
        minimum: int,
        end_index: int,
    ) -> list[int]:
        """Retorna todos os candles elegiveis para evidencia historica."""
        return list(range(max(minimum - 1, 0), max(end_index, 0)))

    def _scenario_evidence_index_batches(
        self,
        minimum: int,
        end_index: int,
        batch_size: int | None = None,
    ) -> list[list[int]]:
        """Quebra todos os pontos elegiveis em lotes sem descartar amostra."""
        indexes = self._scenario_evidence_indexes(minimum, end_index)
        if batch_size is None:
            try:
                batch_size = int(
                    os.getenv("TRADERIA_MT5_LAB_CALCULATION_BATCH_SIZE", "100")
                )
            except ValueError:
                batch_size = 100
        safe_batch_size = max(int(batch_size or 1), 1)
        return [
            indexes[start : start + safe_batch_size]
            for start in range(0, len(indexes), safe_batch_size)
        ]

    def _mt5_scenario_evidence_from_returns(
        self,
        returns: list[float],
        discrimination_events: list[dict[str, bool]] | None = None,
        *,
        source: str = "SCENARIO_ALPHA_BACKTEST_SAMPLE",
    ) -> MT5ScenarioHistoricalEvidence:
        sample_size = len(returns)
        if sample_size <= 0:
            return MT5ScenarioHistoricalEvidence(source="SCENARIO_NO_HISTORICAL_MATCH")
        wins = [item for item in returns if item > 0.0]
        losses = [item for item in returns if item < 0.0]
        gross_profit = sum(wins)
        gross_loss = abs(sum(losses))
        if gross_loss == 0.0 and gross_profit > 0.0:
            profit_factor = float("inf")
        elif gross_loss == 0.0:
            profit_factor = 0.0
        else:
            profit_factor = gross_profit / gross_loss
        return MT5ScenarioHistoricalEvidence(
            sample_size=sample_size,
            win_rate=len(wins) / sample_size,
            avg_return=sum(returns) / sample_size,
            profit_factor=profit_factor,
            max_drawdown=self._scenario_max_drawdown(returns),
            source=source,
            discrimination_summary=self._scenario_discrimination_summary(
                discrimination_events or [],
            ),
            discrimination_metrics=self._scenario_discrimination_metrics(
                discrimination_events or [],
            ),
        )

    def _scenario_discrimination_event(
        self,
        candles: list[object],
        index: int,
        decision: str,
        adjusted_return: float,
        *,
        cache_namespace: tuple[object, ...] | None = None,
    ) -> dict[str, bool]:
        cache_key = (
            cache_namespace,
            int(index),
            str(decision or "").upper(),
        )
        cached = self.mt5_scenario_discrimination_cache.get(cache_key)
        if cached is not None:
            return {"win": adjusted_return > 0.0, **cached}
        history = candles[max(0, index - 100) : index + 1]
        closes = [
            float(getattr(candle, "fechamento", 0.0) or 0.0)
            for candle in history
        ]
        if len(closes) < 6:
            return {"win": adjusted_return > 0.0}
        direction = 1.0 if str(decision).upper() == "BUY" else -1.0
        short = closes[-6:]
        price_delta = short[-1] - short[0]
        recent_rsi = self._rsi_last(closes, min(14, max(len(closes) - 1, 2)))
        previous_rsi = self._rsi_last(closes[:-3], min(14, max(len(closes[:-3]) - 1, 2)))
        rsi_delta = recent_rsi - previous_rsi
        macd_histogram = self._macd_histogram_last(closes)
        previous_macd_histogram = self._macd_histogram_last(closes[:-3])
        atr_recent = self._volatility_last(closes, min(14, len(closes)))
        atr_previous = self._volatility_last(closes[:-3], min(14, max(len(closes[:-3]), 1)))
        momentum = self._momentum_last(closes, min(10, max(len(closes) - 1, 1)))
        previous_momentum = self._momentum_last(
            closes[:-3],
            min(10, max(len(closes[:-3]) - 1, 1)),
        )
        adx_period = min(14, max(len(history) - 1, 2))
        adx = self._adx_from_candles(history, adx_period)
        previous_adx = self._adx_from_candles(history[:-3], adx_period)
        metrics = {
            "RSI divergente": (price_delta * direction > 0.0)
            and (rsi_delta * direction < 0.0),
            "MACD hist divergente": (price_delta * direction > 0.0)
            and ((macd_histogram - previous_macd_histogram) * direction < 0.0),
            "ADX indisponivel": adx is None,
            "ADX baixo": adx is not None and adx < 20.0,
            "ADX caindo": adx is not None and previous_adx is not None and adx < previous_adx,
            "ATR em queda": atr_recent < atr_previous,
            "ATR subindo": atr_recent > atr_previous,
            "Momentum contra": momentum * direction < 0.0,
            "Momentum enfraquecendo": (momentum * direction) < (previous_momentum * direction),
        }
        self.mt5_scenario_discrimination_cache[cache_key] = metrics
        return {"win": adjusted_return > 0.0, **metrics}

    def _macd_histogram_last(self, values: list[float]) -> float:
        if len(values) < 26:
            return 0.0
        macd, signal = self._macd_last(values, 12, 26, 9)
        return macd - signal

    def _macd_last(
        self,
        values: list[float],
        fast_period: int,
        slow_period: int,
        signal_period: int,
    ) -> tuple[float, float]:
        if len(values) < max(fast_period, slow_period):
            return 0.0, 0.0
        fast_series = self._ema_series_last_aligned(values, fast_period)
        slow_series = self._ema_series_last_aligned(values, slow_period)
        macd_series = [
            fast - slow
            for fast, slow in zip(fast_series, slow_series)
        ]
        macd = macd_series[-1]
        signal = self._ema_last(macd_series, signal_period)
        return macd, signal

    def _ema_series_last_aligned(
        self,
        values: list[float],
        period: int,
    ) -> list[float]:
        if not values:
            return []
        safe_period = max(int(period or 1), 1)
        multiplier = 2.0 / (safe_period + 1.0)
        seed_window = values[: min(safe_period, len(values))]
        ema = sum(seed_window) / len(seed_window)
        series: list[float] = []
        for value in values:
            ema = (value * multiplier) + (ema * (1.0 - multiplier))
            series.append(ema)
        return series

    def _ema_last(self, values: list[float], period: int) -> float:
        if not values:
            return 0.0
        safe_period = max(int(period or 1), 1)
        multiplier = 2.0 / (safe_period + 1.0)
        ema = values[0]
        for value in values[1:]:
            ema = (value - ema) * multiplier + ema
        return ema

    def _atr_average_from_candles(
        self,
        candles: list[object],
        period: int,
        average_window: int,
    ) -> float:
        if len(candles) < 2:
            return 0.0
        safe_window = max(int(average_window or period or 1), 1)
        sample = candles[-(safe_window + 1):]
        true_ranges = []
        previous_close = float(getattr(sample[0], "fechamento", 0.0) or 0.0)
        for candle in sample[1:]:
            high = float(getattr(candle, "maxima", 0.0) or 0.0)
            low = float(getattr(candle, "minima", 0.0) or 0.0)
            true_ranges.append(
                max(
                    high - low,
                    abs(high - previous_close),
                    abs(low - previous_close),
                )
            )
            previous_close = float(getattr(candle, "fechamento", 0.0) or 0.0)
        return sum(true_ranges) / len(true_ranges) if true_ranges else 0.0

    def _volume_average_from_candles(
        self,
        candles: list[object],
        period: int,
    ) -> float:
        if not candles:
            return 0.0
        safe_period = max(int(period or 1), 1)
        sample = candles[-safe_period:]
        values = [float(getattr(candle, "volume", 0.0) or 0.0) for candle in sample]
        return sum(values) / len(values) if values else 0.0

    def _adx_from_candles(
        self,
        candles: list[object],
        period: int,
    ) -> float | None:
        safe_period = max(int(period or 1), 1)
        if len(candles) <= safe_period:
            return None
        plus_dm: list[float] = []
        minus_dm: list[float] = []
        true_ranges: list[float] = []
        for previous, current in zip(candles[:-1], candles[1:]):
            previous_high = float(getattr(previous, "maxima", 0.0) or 0.0)
            previous_low = float(getattr(previous, "minima", 0.0) or 0.0)
            previous_close = float(getattr(previous, "fechamento", 0.0) or 0.0)
            current_high = float(getattr(current, "maxima", 0.0) or 0.0)
            current_low = float(getattr(current, "minima", 0.0) or 0.0)
            up_move = current_high - previous_high
            down_move = previous_low - current_low
            plus_dm.append(up_move if up_move > down_move and up_move > 0 else 0.0)
            minus_dm.append(down_move if down_move > up_move and down_move > 0 else 0.0)
            true_ranges.append(
                max(
                    current_high - current_low,
                    abs(current_high - previous_close),
                    abs(current_low - previous_close),
                )
            )
        dx_values: list[float] = []
        for index in range(safe_period, len(true_ranges) + 1):
            tr_sum = sum(true_ranges[index - safe_period : index])
            if tr_sum == 0.0:
                continue
            plus_di = 100.0 * sum(plus_dm[index - safe_period : index]) / tr_sum
            minus_di = 100.0 * sum(minus_dm[index - safe_period : index]) / tr_sum
            denominator = plus_di + minus_di
            if denominator == 0.0:
                continue
            dx_values.append(100.0 * abs(plus_di - minus_di) / denominator)
        if not dx_values:
            return None
        return sum(dx_values[-safe_period:]) / len(dx_values[-safe_period:])

    def _scenario_discrimination_summary(
        self,
        events: list[dict[str, bool]],
    ) -> str:
        if not events:
            return "Sem eventos para diferenciar vencedores e nao vencedores."
        metrics = self._scenario_discrimination_metrics(events)
        winners_count = int(metrics.get("_sample", {}).get("winners", 0.0))
        losers_count = int(metrics.get("_sample", {}).get("losers", 0.0))
        if not winners_count or not losers_count:
            return (
                f"Amostra unilateral: {winners_count} vencedores e "
                f"{losers_count} nao vencedores."
            )
        summaries = []
        for indicator, values in metrics.items():
            if indicator == "_sample":
                continue
            winner_rate = float(values.get("winner_rate", 0.0) or 0.0)
            loser_rate = float(values.get("loser_rate", 0.0) or 0.0)
            difference = float(values.get("difference", 0.0) or 0.0)
            summaries.append((difference, indicator, winner_rate, loser_rate))
        summaries.sort(reverse=True)
        parts = []
        for difference, indicator, winner_rate, loser_rate in summaries:
            if abs(difference) < 0.10:
                continue
            label = (
                "mais nos nao vencedores"
                if difference > 0
                else "mais nos vencedores"
            )
            parts.append(
                f"{indicator}: V {winner_rate:.0%} x NV {loser_rate:.0%} ({label})"
            )
        if not parts:
            return "Nenhum indicador discriminou vencedores e nao vencedores com diferenca relevante."
        return " | ".join(parts[:3])

    def _scenario_discrimination_metrics(
        self,
        events: list[dict[str, bool]],
    ) -> dict[str, dict[str, float]]:
        indicators = (
            "RSI divergente",
            "MACD hist divergente",
            "ADX indisponivel",
            "ADX baixo",
            "ADX caindo",
            "ATR em queda",
            "ATR subindo",
            "Momentum contra",
            "Momentum enfraquecendo",
        )
        winners = [event for event in events if event.get("win")]
        losers = [event for event in events if not event.get("win")]
        metrics: dict[str, dict[str, float]] = {
            "_sample": {
                "winners": float(len(winners)),
                "losers": float(len(losers)),
                "total": float(len(events)),
            }
        }
        for indicator in indicators:
            winner_rate = (
                sum(1 for event in winners if event.get(indicator)) / len(winners)
                if winners
                else 0.0
            )
            loser_rate = (
                sum(1 for event in losers if event.get(indicator)) / len(losers)
                if losers
                else 0.0
            )
            metrics[indicator] = {
                "winner_rate": winner_rate,
                "loser_rate": loser_rate,
                "difference": loser_rate - winner_rate,
            }
        return metrics

    def _scenario_max_drawdown(self, returns: list[float]) -> float:
        equity = 0.0
        peak = 0.0
        max_drawdown = 0.0
        for item in returns:
            equity += item
            peak = max(peak, equity)
            max_drawdown = max(max_drawdown, peak - equity)
        return max_drawdown

    def _mt5_research_certification(
        self,
        row: object,
    ) -> TraderIACertificationResult:
        return self.traderia_certification_engine.from_research_metrics(
            win_rate=float(getattr(row, "win_rate", 0.0) or 0.0),
            profit_factor=float(getattr(row, "profit_factor", 0.0) or 0.0),
            avg_return=float(getattr(row, "avg_return", 0.0) or 0.0),
            max_drawdown=float(getattr(row, "max_drawdown", 0.0) or 0.0),
            sample_size=int(getattr(row, "sample_size", 0) or 0),
        )

    def _mt5_research_certification_from_evidence(
        self,
        evidence: MT5ScenarioHistoricalEvidence,
    ) -> TraderIACertificationResult:
        return self.traderia_certification_engine.from_research_metrics(
            win_rate=evidence.win_rate,
            profit_factor=evidence.profit_factor,
            avg_return=evidence.avg_return,
            max_drawdown=evidence.max_drawdown,
            sample_size=evidence.sample_size,
        )

    def _mt5_parameterized_candidate(
        self,
        row: object,
        model: str,
        parameters: dict[str, object],
    ) -> dict[str, object]:
        row = self._mt5_candidate_row_for_parameters(row, parameters)
        alpha_id = str(parameters.get("alpha", "ALPHA001")).upper()
        if alpha_id == "ALPHA002":
            return self._trend_pullback_parameterized_candidate(row, parameters)
        if alpha_id == "ALPHA003":
            return self._breakout_consolidation_parameterized_candidate(row, parameters)
        if alpha_id == "ALPHA004":
            return self._rsi_reversal_parameterized_candidate(row, parameters)
        if alpha_id == "ALPHA005":
            return self._donchian_breakout_parameterized_candidate(row, parameters)
        if alpha_id == "ALPHA006":
            return self._adx_trend_strength_parameterized_candidate(row, parameters)
        if alpha_id == "ALPHA007":
            return self._macd_momentum_shift_parameterized_candidate(row, parameters)
        if alpha_id == "ALPHA008":
            return self._bollinger_volatility_expansion_parameterized_candidate(row, parameters)
        if alpha_id == "ALPHA009":
            return self._atr_volatility_regime_parameterized_candidate(row, parameters)
        if alpha_id == "ALPHA010":
            return self._donchian_structure_breakout_parameterized_candidate(row, parameters)
        if alpha_id == "ALPHA011":
            return self._pivot_rejection_parameterized_candidate(row, parameters)
        if alpha_id == "ALPHA012":
            return self._vwap_mean_reversion_parameterized_candidate(row, parameters)
        if alpha_id == "ALPHA013":
            return self._support_resistance_reaction_parameterized_candidate(row, parameters)
        if alpha_id == "ALPHA014":
            return self._multi_timeframe_alignment_parameterized_candidate(row, parameters)
        if alpha_id == "ALPHA015":
            return self._liquidity_spread_filter_parameterized_candidate(row, parameters)
        if alpha_id == "ALPHA016":
            return self._beta002_reversal_signal_parameterized_candidate(row, parameters)
        if alpha_id == "ALPHA017":
            return self._multi_currency_grid_mean_reversion_parameterized_candidate(
                row,
                parameters,
            )
        if model == "MA_RSI_FILTER":
            return self._ma_rsi_parameterized_candidate(row, parameters)
        if model == "RSI_REVERSAL":
            return self._rsi_reversal_parameterized_candidate(row, parameters)
        return self._trend_momentum_parameterized_candidate(row, parameters)

    def _mt5_candidate_row_for_parameters(
        self,
        row: object,
        parameters: dict[str, object],
    ) -> object:
        """Aplica as EMAs pesquisadas ao candle historico sem contaminar o runtime."""
        closes = list(getattr(row, "historical_closes", ()) or ())
        ema_values = dict(getattr(row, "historical_ema_values", {}) or {})
        if not closes and not ema_values:
            return row
        try:
            ema_short = max(int(float(parameters.get("ema_curta", 9) or 9)), 1)
            ema_long = max(int(float(parameters.get("ema_longa", 21) or 21)), 1)
        except (TypeError, ValueError):
            return row
        from types import SimpleNamespace

        values = dict(vars(row)) if hasattr(row, "__dict__") else {}
        short_average = float(
            ema_values[ema_short]
            if ema_short in ema_values
            else self._ema_last(closes, ema_short)
        )
        long_average = float(
            ema_values[ema_long]
            if ema_long in ema_values
            else self._ema_last(closes, ema_long)
        )
        values.update(
            short_average=short_average,
            long_average=long_average,
            ema_fast=short_average,
            ema_slow=long_average,
            trend=self._trend_from_averages(short_average, long_average),
        )
        return SimpleNamespace(**values)

    def _indicator_unavailable_candidate(self, *indicators: str) -> dict[str, object]:
        missing = ", ".join(indicators)
        return {
            "decision": "WAIT",
            "score": 0.0,
            "reason": f"INDICADOR_INDISPONIVEL: {missing}.",
        }

    def _missing_indicators(self, row: object, *names: str) -> tuple[str, ...]:
        missing: list[str] = []
        for name in names:
            value = getattr(row, name, None)
            if value in (None, ""):
                missing.append(name)
        return tuple(missing)

    def _trend_momentum_parameterized_candidate(
        self,
        row: object,
        parameters: dict[str, object],
    ) -> dict[str, object]:
        trend = str(getattr(row, "trend", "INDEFINIDA")).upper()
        momentum = float(getattr(row, "momentum", 0.0) or 0.0)
        volatility = abs(float(getattr(row, "volatility", 0.0) or 0.0))
        confidence = float(getattr(row, "confidence", 0.0) or 0.0)
        momentum_threshold = float(parameters["momentum_threshold"])
        volatility_threshold = float(parameters["volatility_threshold"])
        rr = float(parameters["rr"])
        atr_stop_factor = float(parameters["atr_stop_factor"])
        parameter_fit = self._mt5_parameter_fit(row, parameters)
        aligned_buy = trend == "ALTA" and momentum > momentum_threshold
        aligned_sell = trend == "BAIXA" and momentum < -momentum_threshold
        aligned = aligned_buy or aligned_sell
        decision = "BUY" if aligned_buy else "SELL" if aligned_sell else "WAIT"
        score = 0.0
        if aligned and volatility >= volatility_threshold:
            score = confidence + 0.20
            score += min(volatility * 25.0, 0.15)
            score += self._rr_score_adjustment(rr)
            score += self._atr_score_adjustment(volatility, atr_stop_factor)
            score += parameter_fit
        return {
            "decision": decision,
            "score": min(score, 1.0),
            "reason": (
                "Tendencia, momentum e volatilidade atendem o cenario."
                if score > 0
                else "Cenario nao confirmou tendencia/momentum/volatilidade."
            ),
        }

    def _ma_rsi_parameterized_candidate(
        self,
        row: object,
        parameters: dict[str, object],
    ) -> dict[str, object]:
        short_average = float(getattr(row, "short_average", 0.0) or 0.0)
        long_average = float(getattr(row, "long_average", 0.0) or 0.0)
        rsi = float(getattr(row, "rsi", 50.0) or 50.0)
        confidence = float(getattr(row, "confidence", 0.0) or 0.0)
        rsi_oversold = float(parameters["rsi_sobrevenda"])
        rsi_overbought = float(parameters["rsi_sobrecompra"])
        rr = float(parameters["rr"])
        if long_average <= 0:
            return {"decision": "WAIT", "score": 0.0, "reason": "Medias indisponiveis."}
        ma_distance = abs((short_average - long_average) / long_average)
        buy = short_average < long_average and rsi < rsi_overbought
        sell = short_average > long_average and rsi > rsi_oversold
        decision = "BUY" if buy else "SELL" if sell else "WAIT"
        score = 0.0
        if decision != "WAIT":
            score = confidence + min(ma_distance * 20.0, 0.20)
            score += self._rsi_band_score_adjustment(
                rsi,
                rsi_oversold,
                rsi_overbought,
            )
            score += self._rr_score_adjustment(rr)
            score += self._mt5_parameter_fit(row, parameters)
        return {
            "decision": decision,
            "score": min(score, 1.0),
            "reason": (
                "Medias e RSI atendem o cenario parametrizado."
                if decision != "WAIT"
                else "Medias e RSI nao validaram o cenario."
            ),
        }

    def _rsi_reversal_parameterized_candidate(
        self,
        row: object,
        parameters: dict[str, object],
    ) -> dict[str, object]:
        rsi = float(getattr(row, "rsi", 50.0) or 50.0)
        confidence = float(getattr(row, "confidence", 0.0) or 0.0)
        rsi_oversold = float(parameters["rsi_sobrevenda"])
        rsi_overbought = float(parameters["rsi_sobrecompra"])
        rr = float(parameters["rr"])
        if rsi <= rsi_oversold:
            decision = "BUY"
        elif rsi >= rsi_overbought:
            decision = "SELL"
        else:
            decision = "WAIT"
        score = 0.0
        if decision != "WAIT":
            score = confidence + 0.12 + self._rr_score_adjustment(rr)
            score += self._rsi_extreme_score_adjustment(
                rsi,
                rsi_oversold,
                rsi_overbought,
            )
            score += self._atr_score_adjustment(
                abs(float(getattr(row, "volatility", 0.0) or 0.0)),
                float(parameters["atr_stop_factor"]),
            )
        return {
            "decision": decision,
            "score": min(score, 1.0),
            "reason": (
                "RSI extremo validou reversao parametrizada."
                if decision != "WAIT"
                else "RSI sem extremo para o cenario de reversao."
            ),
        }

    def _trend_pullback_parameterized_candidate(
        self,
        row: object,
        parameters: dict[str, object],
    ) -> dict[str, object]:
        missing = self._missing_indicators(row, "last_price", "short_average", "long_average", "rsi", "adx")
        if missing:
            return self._indicator_unavailable_candidate(*missing)
        trend = str(getattr(row, "trend", "INDEFINIDA")).upper()
        price = float(getattr(row, "last_price", 0.0) or 0.0)
        short_average = float(getattr(row, "short_average", 0.0) or 0.0)
        long_average = float(getattr(row, "long_average", 0.0) or 0.0)
        rsi = float(getattr(row, "rsi", 50.0) or 50.0)
        confidence = float(getattr(row, "confidence", 0.0) or 0.0)
        tolerance = float(parameters.get("pullback_tolerance", 0.001) or 0.001)
        adx = float(getattr(row, "adx") or 0.0)
        adx_min = float(parameters.get("adx_min", 20.0) or 20.0)
        rr = float(parameters["rr"])
        atr_stop_factor = float(parameters["atr_stop_factor"])
        if price <= 0 or short_average <= 0 or long_average <= 0 or adx < adx_min:
            return {"decision": "WAIT", "score": 0.0, "reason": "Pullback sem tendencia/medias/ADX validos."}
        buy = trend == "ALTA" and long_average < price <= short_average * (1.0 + tolerance)
        sell = trend == "BAIXA" and short_average * (1.0 - tolerance) <= price < long_average
        decision = "BUY" if buy else "SELL" if sell else "WAIT"
        score = 0.0
        if decision != "WAIT":
            score = confidence + 0.14
            score += self._rsi_band_score_adjustment(rsi, 35.0, 65.0)
            score += self._rr_score_adjustment(rr)
            score += self._atr_score_adjustment(abs(float(getattr(row, "volatility", 0.0) or 0.0)), atr_stop_factor)
        return {
            "decision": decision,
            "score": min(score, 1.0),
            "reason": (
                "Pullback em tendencia validado perto da media."
                if decision != "WAIT"
                else "Preco nao esta em pullback valido na tendencia."
            ),
        }

    def _breakout_consolidation_parameterized_candidate(
        self,
        row: object,
        parameters: dict[str, object],
    ) -> dict[str, object]:
        momentum = float(getattr(row, "momentum", 0.0) or 0.0)
        volatility = abs(float(getattr(row, "volatility", 0.0) or 0.0))
        confidence = float(getattr(row, "confidence", 0.0) or 0.0)
        breakout_momentum = float(parameters["momentum_threshold"])
        consolidation_volatility = float(parameters["volatility_threshold"])
        rr = float(parameters["rr"])
        atr_stop_factor = float(parameters["atr_stop_factor"])
        buy = volatility <= consolidation_volatility and momentum >= breakout_momentum
        sell = volatility <= consolidation_volatility and momentum <= -breakout_momentum
        decision = "BUY" if buy else "SELL" if sell else "WAIT"
        score = 0.0
        if decision != "WAIT":
            score = confidence + 0.16 + self._rr_score_adjustment(rr)
            score += self._atr_score_adjustment(volatility, atr_stop_factor)
        return {
            "decision": decision,
            "score": min(score, 1.0),
            "reason": (
                "Consolidacao com momentum de rompimento validado."
                if decision != "WAIT"
                else "Sem consolidacao/rompimento suficiente."
            ),
        }

    def _donchian_breakout_parameterized_candidate(
        self,
        row: object,
        parameters: dict[str, object],
    ) -> dict[str, object]:
        price = float(getattr(row, "last_price", 0.0) or 0.0)
        day_high = float(getattr(row, "day_high", 0.0) or 0.0)
        day_low = float(getattr(row, "day_low", 0.0) or 0.0)
        momentum = float(getattr(row, "momentum", 0.0) or 0.0)
        confidence = float(getattr(row, "confidence", 0.0) or 0.0)
        buffer = float(parameters.get("breakout_buffer", 0.0001) or 0.0001)
        momentum_threshold = float(parameters["momentum_threshold"])
        rr = float(parameters["rr"])
        atr_stop_factor = float(parameters["atr_stop_factor"])
        if price <= 0 or day_high <= 0 or day_low <= 0:
            return {"decision": "WAIT", "score": 0.0, "reason": "Canal Donchian indisponivel."}
        buy = price >= day_high * (1.0 - buffer) and momentum >= momentum_threshold
        sell = price <= day_low * (1.0 + buffer) and momentum <= -momentum_threshold
        decision = "BUY" if buy else "SELL" if sell else "WAIT"
        score = 0.0
        if decision != "WAIT":
            score = confidence + 0.18 + self._rr_score_adjustment(rr)
            score += self._atr_score_adjustment(abs(float(getattr(row, "volatility", 0.0) or 0.0)), atr_stop_factor)
        return {
            "decision": decision,
            "score": min(score, 1.0),
            "reason": (
                "Rompimento Donchian validado com momentum."
                if decision != "WAIT"
                else "Preco nao rompeu canal Donchian com momentum."
            ),
        }

    def _adx_trend_strength_parameterized_candidate(
        self,
        row: object,
        parameters: dict[str, object],
    ) -> dict[str, object]:
        missing = self._missing_indicators(row, "ema_fast", "ema_slow", "adx", "atr", "momentum")
        if missing:
            return self._indicator_unavailable_candidate(*missing)
        ema_fast = float(getattr(row, "ema_fast") or 0.0)
        ema_slow = float(getattr(row, "ema_slow") or 0.0)
        adx = float(getattr(row, "adx") or 0.0)
        atr = float(getattr(row, "atr") or 0.0)
        momentum = float(getattr(row, "momentum") or 0.0)
        adx_min = float(parameters.get("adx_min", 25.0) or 25.0)
        if adx < adx_min or atr <= 0.0:
            return {"decision": "WAIT", "score": 0.0, "reason": "ADX/ATR nao confirmou tendencia forte."}
        buy = ema_fast > ema_slow and momentum > float(parameters["momentum_threshold"])
        sell = ema_fast < ema_slow and momentum < -float(parameters["momentum_threshold"])
        decision = "BUY" if buy else "SELL" if sell else "WAIT"
        score = 0.0
        if decision != "WAIT":
            score = min(1.0, 0.35 + min(adx / 100.0, 0.35) + self._atr_score_adjustment(abs(float(getattr(row, "volatility", 0.0) or 0.0)), float(parameters["atr_stop_factor"])))
        return {
            "decision": decision,
            "score": score,
            "reason": "ADX alto com medias e momentum alinhados." if decision != "WAIT" else "Tendencia forte sem alinhamento direcional.",
        }

    def _macd_momentum_shift_parameterized_candidate(
        self,
        row: object,
        parameters: dict[str, object],
    ) -> dict[str, object]:
        missing = self._missing_indicators(row, "macd", "macd_signal", "ema_fast", "ema_slow", "atr")
        if missing:
            return self._indicator_unavailable_candidate(*missing)
        macd = float(getattr(row, "macd") or 0.0)
        signal = float(getattr(row, "macd_signal") or 0.0)
        ema_fast = float(getattr(row, "ema_fast") or 0.0)
        ema_slow = float(getattr(row, "ema_slow") or 0.0)
        atr = float(getattr(row, "atr") or 0.0)
        if atr <= 0.0:
            return self._indicator_unavailable_candidate("atr")
        buy = macd > signal and ema_fast >= ema_slow
        sell = macd < signal and ema_fast <= ema_slow
        decision = "BUY" if buy else "SELL" if sell else "WAIT"
        score = 0.0
        if decision != "WAIT":
            spread = abs(macd - signal)
            score = min(1.0, 0.38 + min(spread * 1000.0, 0.20) + self._rr_score_adjustment(float(parameters["rr"])))
        return {
            "decision": decision,
            "score": score,
            "reason": "MACD e sinal indicam mudanca de momentum." if decision != "WAIT" else "MACD sem cruzamento alinhado.",
        }

    def _bollinger_volatility_expansion_parameterized_candidate(
        self,
        row: object,
        parameters: dict[str, object],
    ) -> dict[str, object]:
        missing = self._missing_indicators(row, "bollinger_upper", "bollinger_lower", "atr", "momentum", "tick_volume", "tick_volume_average")
        if missing:
            return self._indicator_unavailable_candidate(*missing)
        price = float(getattr(row, "last_price", 0.0) or 0.0)
        upper = float(getattr(row, "bollinger_upper") or 0.0)
        lower = float(getattr(row, "bollinger_lower") or 0.0)
        atr = float(getattr(row, "atr") or 0.0)
        momentum = float(getattr(row, "momentum") or 0.0)
        volume = float(getattr(row, "tick_volume") or 0.0)
        volume_average = float(getattr(row, "tick_volume_average") or 0.0)
        width = max(upper - lower, 0.0)
        threshold = float(parameters.get("bollinger_width_threshold", 0.0008) or 0.0008)
        if atr <= 0.0 or volume_average <= 0.0 or width > threshold:
            return {"decision": "WAIT", "score": 0.0, "reason": "Sem compressao/volume suficiente para expansao Bollinger."}
        buy = price >= upper and momentum > 0 and volume >= volume_average
        sell = price <= lower and momentum < 0 and volume >= volume_average
        decision = "BUY" if buy else "SELL" if sell else "WAIT"
        score = 0.0
        if decision != "WAIT":
            score = min(1.0, 0.40 + self._rr_score_adjustment(float(parameters["rr"])) + min(volume / volume_average - 1.0, 0.20))
        return {
            "decision": decision,
            "score": score,
            "reason": "Bollinger comprimida com rompimento e tick volume." if decision != "WAIT" else "Sem rompimento Bollinger valido.",
        }

    def _atr_volatility_regime_parameterized_candidate(
        self,
        row: object,
        parameters: dict[str, object],
    ) -> dict[str, object]:
        missing = self._missing_indicators(row, "atr", "atr_average", "volatility", "ema_fast", "ema_slow")
        if missing:
            return self._indicator_unavailable_candidate(*missing)
        atr = float(getattr(row, "atr") or 0.0)
        atr_average = float(getattr(row, "atr_average") or 0.0)
        ema_fast = float(getattr(row, "ema_fast") or 0.0)
        ema_slow = float(getattr(row, "ema_slow") or 0.0)
        if atr <= 0.0 or atr_average <= 0.0:
            return self._indicator_unavailable_candidate("atr", "atr_average")
        ratio = atr / atr_average
        regime = str(parameters.get("atr_regime", "MEDIUM")).upper()
        current = "HIGH" if ratio >= 1.2 else "LOW" if ratio <= 0.8 else "MEDIUM"
        if current != regime:
            return {"decision": "WAIT", "score": 0.0, "reason": f"Regime ATR atual {current} diferente do pesquisado {regime}."}
        decision = "BUY" if ema_fast > ema_slow else "SELL" if ema_fast < ema_slow else "WAIT"
        score = 0.0 if decision == "WAIT" else min(1.0, 0.42 + min(abs(ratio - 1.0), 0.25))
        return {
            "decision": decision,
            "score": score,
            "reason": f"Regime ATR {current} com medias direcionais." if decision != "WAIT" else "Regime ATR sem direcao por medias.",
        }

    def _donchian_structure_breakout_parameterized_candidate(
        self,
        row: object,
        parameters: dict[str, object],
    ) -> dict[str, object]:
        missing = self._missing_indicators(row, "donchian_high", "donchian_low", "swing_high", "swing_low", "atr", "momentum")
        if missing:
            return self._indicator_unavailable_candidate(*missing)
        price = float(getattr(row, "last_price", 0.0) or 0.0)
        high = max(float(getattr(row, "donchian_high") or 0.0), float(getattr(row, "swing_high") or 0.0))
        low = min(float(getattr(row, "donchian_low") or 0.0), float(getattr(row, "swing_low") or 0.0))
        momentum = float(getattr(row, "momentum") or 0.0)
        threshold = float(parameters["momentum_threshold"])
        buy = price >= high and momentum >= threshold
        sell = price <= low and momentum <= -threshold
        decision = "BUY" if buy else "SELL" if sell else "WAIT"
        score = 0.0 if decision == "WAIT" else min(1.0, 0.44 + self._rr_score_adjustment(float(parameters["rr"])))
        return {
            "decision": decision,
            "score": score,
            "reason": "Rompimento estrutural Donchian/Swing confirmado." if decision != "WAIT" else "Sem rompimento estrutural relevante.",
        }

    def _pivot_rejection_parameterized_candidate(
        self,
        row: object,
        parameters: dict[str, object],
    ) -> dict[str, object]:
        missing = self._missing_indicators(row, "pivot", "rsi", "atr")
        if missing:
            return self._indicator_unavailable_candidate(*missing)
        price = float(getattr(row, "last_price", 0.0) or 0.0)
        pivot = float(getattr(row, "pivot") or 0.0)
        rsi = float(getattr(row, "rsi") or 50.0)
        atr = float(getattr(row, "atr") or 0.0)
        if pivot <= 0.0 or atr <= 0.0:
            return self._indicator_unavailable_candidate("pivot", "atr")
        near_pivot = abs(price - pivot) <= atr
        buy = near_pivot and price > pivot and rsi <= float(parameters["rsi_sobrecompra"])
        sell = near_pivot and price < pivot and rsi >= float(parameters["rsi_sobrevenda"])
        decision = "BUY" if buy else "SELL" if sell else "WAIT"
        score = 0.0 if decision == "WAIT" else min(1.0, 0.43 + self._rsi_band_score_adjustment(rsi, float(parameters["rsi_sobrevenda"]), float(parameters["rsi_sobrecompra"])))
        return {
            "decision": decision,
            "score": score,
            "reason": "Rejeicao em pivot com RSI compativel." if decision != "WAIT" else "Sem rejeicao objetiva em pivot.",
        }

    def _vwap_mean_reversion_parameterized_candidate(
        self,
        row: object,
        parameters: dict[str, object],
    ) -> dict[str, object]:
        missing = self._missing_indicators(row, "vwap", "z_score", "rsi", "atr")
        if missing:
            return self._indicator_unavailable_candidate(*missing)
        price = float(getattr(row, "last_price", 0.0) or 0.0)
        vwap = float(getattr(row, "vwap") or 0.0)
        z_score = float(getattr(row, "z_score") or 0.0)
        rsi = float(getattr(row, "rsi") or 50.0)
        threshold = float(parameters.get("z_threshold", 1.5) or 1.5)
        if vwap <= 0.0:
            return self._indicator_unavailable_candidate("vwap")
        buy = price < vwap and z_score <= -threshold and rsi <= float(parameters["rsi_sobrevenda"])
        sell = price > vwap and z_score >= threshold and rsi >= float(parameters["rsi_sobrecompra"])
        decision = "BUY" if buy else "SELL" if sell else "WAIT"
        score = 0.0 if decision == "WAIT" else min(1.0, 0.45 + min(abs(z_score) / 10.0, 0.20))
        return {
            "decision": decision,
            "score": score,
            "reason": "Distancia extrema da VWAP sugere reversao a media." if decision != "WAIT" else "VWAP/Z-Score sem extremo suficiente.",
        }

    def _multi_currency_grid_mean_reversion_parameterized_candidate(
        self,
        row: object,
        parameters: dict[str, object],
    ) -> dict[str, object]:
        missing = self._missing_indicators(
            row,
            "bollinger_upper",
            "bollinger_lower",
            "z_score",
            "rsi",
            "adx",
            "atr",
        )
        if missing:
            return self._indicator_unavailable_candidate(*missing)
        price = float(getattr(row, "last_price", 0.0) or 0.0)
        upper = float(getattr(row, "bollinger_upper") or 0.0)
        lower = float(getattr(row, "bollinger_lower") or 0.0)
        z_score = float(getattr(row, "z_score") or 0.0)
        rsi = float(getattr(row, "rsi") or 50.0)
        adx = float(getattr(row, "adx") or 0.0)
        atr = float(getattr(row, "atr") or 0.0)
        z_threshold = float(parameters.get("z_threshold", 2.0) or 2.0)
        adx_max = float(parameters.get("adx_max", 22.0) or 22.0)
        band_width_atr_max = float(
            parameters.get("band_width_atr_max", 6.0) or 6.0
        )
        if price <= 0.0 or upper <= lower or atr <= 0.0:
            return self._indicator_unavailable_candidate(
                "last_price",
                "bollinger_bands",
                "atr",
            )
        if adx > adx_max:
            return {
                "decision": "WAIT",
                "score": 0.0,
                "reason": "ADX alto: grade de reversao bloqueada em mercado tendencial.",
            }
        band_width_atr = (upper - lower) / atr
        if band_width_atr > band_width_atr_max:
            return {
                "decision": "WAIT",
                "score": 0.0,
                "reason": "Bandas largas demais em relacao ao ATR para reversao controlada.",
            }
        buy = (
            price <= lower
            and z_score <= -z_threshold
            and rsi <= float(parameters["rsi_sobrevenda"])
        )
        sell = (
            price >= upper
            and z_score >= z_threshold
            and rsi >= float(parameters["rsi_sobrecompra"])
        )
        decision = "BUY" if buy else "SELL" if sell else "WAIT"
        score = 0.0
        if decision != "WAIT":
            z_component = min((abs(z_score) - z_threshold) / 4.0, 0.20)
            adx_component = min(max((adx_max - adx) / max(adx_max, 1.0), 0.0), 0.20)
            score = min(1.0, 0.50 + z_component + adx_component)
        return {
            "decision": decision,
            "score": score,
            "reason": (
                "Extremo Bollinger/Z-Score com RSI e ADX favoraveis a reversao."
                if decision != "WAIT"
                else "Sem extremo estatistico completo para reversao a media."
            ),
        }

    def _support_resistance_reaction_parameterized_candidate(
        self,
        row: object,
        parameters: dict[str, object],
    ) -> dict[str, object]:
        missing = self._missing_indicators(row, "support", "resistance", "swing_high", "swing_low", "rsi", "atr")
        if missing:
            return self._indicator_unavailable_candidate(*missing)
        price = float(getattr(row, "last_price", 0.0) or 0.0)
        support = min(float(getattr(row, "support") or 0.0), float(getattr(row, "swing_low") or 0.0))
        resistance = max(float(getattr(row, "resistance") or 0.0), float(getattr(row, "swing_high") or 0.0))
        atr = float(getattr(row, "atr") or 0.0)
        rsi = float(getattr(row, "rsi") or 50.0)
        if atr <= 0.0:
            return self._indicator_unavailable_candidate("atr")
        near_support = abs(price - support) <= atr
        near_resistance = abs(price - resistance) <= atr
        buy = near_support and rsi <= float(parameters["rsi_sobrecompra"])
        sell = near_resistance and rsi >= float(parameters["rsi_sobrevenda"])
        decision = "BUY" if buy else "SELL" if sell else "WAIT"
        score = 0.0 if decision == "WAIT" else min(1.0, 0.44 + self._atr_score_adjustment(abs(float(getattr(row, "volatility", 0.0) or 0.0)), float(parameters["atr_stop_factor"])))
        return {
            "decision": decision,
            "score": score,
            "reason": "Reacao em suporte/resistencia relevante." if decision != "WAIT" else "Preco distante de suporte/resistencia relevante.",
        }

    def _multi_timeframe_alignment_parameterized_candidate(
        self,
        row: object,
        parameters: dict[str, object],
    ) -> dict[str, object]:
        missing = self._missing_indicators(row, "ema_fast", "ema_slow", "momentum")
        if missing:
            return self._indicator_unavailable_candidate(*missing)
        # Nesta fase, o alinhamento usa o timeframe vencedor do Lab e nao consulta
        # outros timeframes no refresh Forex online.
        ema_fast = float(getattr(row, "ema_fast") or 0.0)
        ema_slow = float(getattr(row, "ema_slow") or 0.0)
        momentum = float(getattr(row, "momentum") or 0.0)
        buy = ema_fast > ema_slow and momentum > float(parameters["momentum_threshold"])
        sell = ema_fast < ema_slow and momentum < -float(parameters["momentum_threshold"])
        decision = "BUY" if buy else "SELL" if sell else "WAIT"
        score = 0.0 if decision == "WAIT" else min(1.0, 0.40 + self._mt5_parameter_fit(row, parameters))
        return {
            "decision": decision,
            "score": score,
            "reason": "Timeframe ativo alinhado por EMA e momentum; MTF completo pendente." if decision != "WAIT" else "Sem alinhamento direcional no timeframe ativo.",
        }

    def _liquidity_spread_filter_parameterized_candidate(
        self,
        row: object,
        parameters: dict[str, object],
    ) -> dict[str, object]:
        missing = self._missing_indicators(row, "spread", "spread_average", "tick_volume", "tick_volume_average")
        if missing:
            return self._indicator_unavailable_candidate(*missing)
        spread = float(getattr(row, "spread") or 0.0)
        spread_average = float(getattr(row, "spread_average") or 0.0)
        volume = float(getattr(row, "tick_volume") or 0.0)
        volume_average = float(getattr(row, "tick_volume_average") or 0.0)
        if spread_average <= 0.0 or volume_average <= 0.0:
            return self._indicator_unavailable_candidate("spread_average", "tick_volume_average")
        volume_factor = float(parameters.get("volume_factor", 1.0) or 1.0)
        allowed = spread <= spread_average and volume >= volume_average * volume_factor
        return {
            "decision": "WAIT",
            "score": 0.35 if allowed else 0.0,
            "reason": "Liquidez/spread aceitos como filtro; nao gera direcao sozinho." if allowed else "Spread alto ou tick volume insuficiente.",
        }

    def _beta002_reversal_signal_parameterized_candidate(
        self,
        row: object,
        parameters: dict[str, object],
    ) -> dict[str, object]:
        missing = self._missing_indicators(row, "trend", "momentum", "volatility")
        if missing:
            return self._indicator_unavailable_candidate(*missing)
        trend = str(getattr(row, "trend", "INDEFINIDA") or "INDEFINIDA").upper()
        momentum = float(getattr(row, "momentum", 0.0) or 0.0)
        volatility = abs(float(getattr(row, "volatility", 0.0) or 0.0))
        confidence = float(getattr(row, "confidence", 0.0) or 0.0)
        reversal_strength = abs(
            float(parameters.get("reversal_strength", 0.0003) or 0.0003)
        )
        volatility_threshold = abs(
            float(parameters.get("volatility_threshold", 0.0) or 0.0)
        )
        rr = float(parameters["rr"])
        atr_stop_factor = float(parameters["atr_stop_factor"])
        parameter_fit = self._mt5_parameter_fit(row, parameters)
        buy = trend == "BAIXA" and momentum > reversal_strength
        sell = trend == "ALTA" and momentum < -reversal_strength
        decision = "BUY" if buy else "SELL" if sell else "WAIT"
        score = 0.0
        if decision != "WAIT" and volatility >= volatility_threshold:
            score = confidence + 0.18
            score += min(abs(momentum) * 35.0, 0.18)
            score += min(volatility * 25.0, 0.12)
            score += self._rr_score_adjustment(rr)
            score += self._atr_score_adjustment(volatility, atr_stop_factor)
            score += parameter_fit
        return {
            "decision": decision,
            "score": min(score, 1.0),
            "reason": (
                "Reversao candidata: tendencia previa perdeu continuidade e momentum virou contra o fluxo."
                if score > 0
                else "Sem reversao suficiente por momentum/volatilidade."
            ),
        }

    def _mt5_parameter_fit(
        self,
        row: object,
        parameters: dict[str, object],
    ) -> float:
        volatility = abs(float(getattr(row, "volatility", 0.0) or 0.0))
        momentum = abs(float(getattr(row, "momentum", 0.0) or 0.0))
        ema_short = int(parameters["ema_curta"])
        ema_long = int(parameters["ema_longa"])
        ema_span = max(1, ema_long - ema_short)
        if volatility >= 0.0005 or momentum >= 0.0006:
            preferred_span = 30
        elif volatility <= 0.00015 and momentum <= 0.0003:
            preferred_span = 150
        else:
            preferred_span = 80
        distance = abs(ema_span - preferred_span) / max(preferred_span, ema_span)
        return max(0.0, 0.08 * (1.0 - distance))

    def _rr_score_adjustment(self, rr: float) -> float:
        if rr >= 3.0:
            return 0.06
        if rr >= 2.5:
            return 0.05
        if rr >= 2.0:
            return 0.04
        return 0.02

    def _atr_score_adjustment(self, volatility: float, atr_stop_factor: float) -> float:
        if volatility >= 0.0005:
            preferred = 2.5
        elif volatility <= 0.00015:
            preferred = 1.5
        else:
            preferred = 2.0
        return max(0.0, 0.04 - abs(atr_stop_factor - preferred) * 0.02)

    def _rsi_band_score_adjustment(
        self,
        rsi: float,
        rsi_oversold: float,
        rsi_overbought: float,
    ) -> float:
        if rsi_oversold + 5.0 <= rsi <= rsi_overbought - 5.0:
            return 0.10
        if rsi_oversold <= rsi <= rsi_overbought:
            return 0.05
        return 0.0

    def _rsi_extreme_score_adjustment(
        self,
        rsi: float,
        rsi_oversold: float,
        rsi_overbought: float,
    ) -> float:
        if rsi <= rsi_oversold:
            return min((rsi_oversold - rsi) / 100.0, 0.05)
        if rsi >= rsi_overbought:
            return min((rsi - rsi_overbought) / 100.0, 0.05)
        return 0.0

    def _mt5_heuristic_research_row_from_scenario(
        self,
        scenario: DashboardMT5ScenarioViewModel,
        scenario_ranking: list[DashboardMT5ScenarioViewModel],
    ) -> DashboardMT5HeuristicResearchRowViewModel:
        buy_scenario = self._best_directional_scenario(
            scenario.pair,
            "BUY",
            scenario_ranking,
        )
        sell_scenario = self._best_directional_scenario(
            scenario.pair,
            "SELL",
            scenario_ranking,
        )
        return DashboardMT5HeuristicResearchRowViewModel(
            pair=scenario.pair,
            timeframe=scenario.timeframe,
            recommended_heuristic=scenario.model,
            decision=scenario.decision,
            score=scenario.score,
            confidence=scenario.lab_confidence,
            ict_score=scenario.ict_score,
            ict_grade=scenario.ict_grade,
            ict_status=scenario.ict_status,
            ict_usage=scenario.ict_usage,
            ict_demo_allowed=scenario.ict_demo_allowed,
            ict_rejection_reasons=scenario.ict_rejection_reasons,
            status=scenario.status,
            reason=scenario.reason,
            ideal_timeframe=scenario.timeframe,
            final_configuration={
                "modelo": scenario.model,
                "timeframe": scenario.timeframe,
                "beta_id": scenario.beta_id,
                "beta_version": scenario.beta_version,
                "beta_mode": scenario.beta_mode,
                "beta_reason": scenario.beta_reason,
                **scenario.parameters,
            },
            buy_scenario=self._scenario_summary(buy_scenario),
            sell_scenario=self._scenario_summary(sell_scenario),
            buy_score=float(getattr(buy_scenario, "score", 0.0) or 0.0),
            sell_score=float(getattr(sell_scenario, "score", 0.0) or 0.0),
            score_breakdown={
                "Modelo": scenario.model,
                "Score": f"{scenario.score * 100:.0f} / 100",
                "ICT": f"{scenario.ict_score:.2f}",
                "Classe ICT": scenario.ict_grade,
                "Uso ICT": scenario.ict_usage,
                "Status": scenario.status,
                "Beta": scenario.beta_id,
                "Ajuste Beta": f"{scenario.beta_score_adjustment:.4f}",
                **scenario.parameters,
            },
            diagnostics=[
                f"Cenario vencedor por par/timeframe: {scenario.model}",
                f"Decisao: {scenario.decision}",
                f"Beta: {scenario.beta_id} ({scenario.beta_version})",
                f"ICT: {scenario.ict_score:.2f} ({scenario.ict_grade})",
                f"Motivo: {scenario.reason}",
            ],
        )

    def _best_directional_scenario(
        self,
        pair: str,
        decision: str,
        scenario_ranking: list[DashboardMT5ScenarioViewModel],
    ) -> DashboardMT5ScenarioViewModel | None:
        pair_key = str(pair).upper()
        candidates = [
            scenario
            for scenario in scenario_ranking
            if scenario.pair.upper() == pair_key and scenario.decision == decision
            and not self._mt5_research_only_parameters(
                dict(getattr(scenario, "parameters", {}) or {})
            )
        ]
        if not candidates:
            return None
        return max(candidates, key=self._mt5_lab_target_rank)

    def _scenario_summary(
        self,
        scenario: DashboardMT5ScenarioViewModel | None,
    ) -> dict[str, str]:
        if scenario is None:
            return {}
        return {
            "timeframe": scenario.timeframe,
            "modelo": scenario.model,
            "score": f"{scenario.score:.4f}",
            "confianca_lab": f"{scenario.lab_confidence:.4f}",
            "status": scenario.status,
            **scenario.parameters,
        }

    def _mt5_heuristic_research_row(
        self,
        row: object,
    ) -> DashboardMT5HeuristicResearchRowViewModel:
        if str(getattr(row, "status", "")).upper() != "OK":
            return DashboardMT5HeuristicResearchRowViewModel(
                pair=str(getattr(row, "pair", "N/D")),
                timeframe=str(getattr(row, "timeframe", "H1")),
                status="REJEITADO",
                reason=str(getattr(row, "reason", "Par sem dados MT5.")),
            )

        candidates = [
            self._trend_momentum_candidate(row),
            self._ma_rsi_candidate(row),
            self._rsi_reversal_candidate(row),
        ]
        best = max(candidates, key=lambda item: item["score"])
        status = "APROVADO" if best["score"] >= 0.55 else "REJEITADO"
        certification = self._mt5_research_certification(row)
        return DashboardMT5HeuristicResearchRowViewModel(
            pair=str(getattr(row, "pair", "N/D")),
            timeframe=str(getattr(row, "timeframe", "H1")),
            recommended_heuristic=str(best["heuristic"]),
            decision=str(best["decision"]),
            score=float(best["score"]),
            confidence=self._mt5_row_lab_confidence(row),
            ict_score=certification.ict_score,
            ict_grade=certification.grade,
            ict_status=certification.status,
            ict_usage=certification.usage,
            ict_demo_allowed=certification.demo_allowed,
            ict_rejection_reasons=certification.rejection_reasons,
            status=status,
            reason=str(best["reason"]),
            score_breakdown={
                str(key): str(value)
                for key, value in dict(best.get("breakdown", {})).items()
            },
            diagnostics=[
                str(item) for item in list(best.get("diagnostics", []) or [])
            ],
        )

    def _trend_momentum_candidate(self, row: object) -> dict[str, object]:
        trend = str(getattr(row, "trend", "INDEFINIDA")).upper()
        momentum = float(getattr(row, "momentum", 0.0) or 0.0)
        volatility = abs(float(getattr(row, "volatility", 0.0) or 0.0))
        rsi = float(getattr(row, "rsi", 50.0) or 50.0)
        confidence = float(getattr(row, "confidence", 0.0) or 0.0)
        aligned_buy = trend == "ALTA" and momentum > 0 and rsi < 70.0
        aligned_sell = trend == "BAIXA" and momentum < 0 and rsi > 30.0
        aligned = aligned_buy or aligned_sell
        decision = "BUY" if aligned_buy else "SELL" if aligned_sell else "WAIT"
        score = confidence
        if aligned:
            score += 0.20
        if volatility > 0:
            score += min(volatility * 25.0, 0.15)
        return {
            "heuristic": "TREND_MOMENTUM",
            "decision": decision,
            "score": min(score if aligned else 0.0, 1.0),
            "reason": (
                "Tendencia e momentum alinhados."
                if aligned
                else "Tendencia e momentum nao estao alinhados."
            ),
            "breakdown": {
                "Trend Alignment": "30 / 30" if aligned else "0 / 30",
                "Momentum": "20 / 20" if momentum != 0 else "0 / 20",
                "Volatilidade": (
                    f"{min(volatility * 25.0, 0.15) * 100:.0f} / 15"
                    if volatility > 0
                    else "0 / 15"
                ),
                "Confianca base": f"{confidence * 100:.0f} / 100",
                "Total": f"{min(score if aligned else 0.0, 1.0) * 100:.0f} / 100",
            },
            "diagnostics": [
                f"Tendencia: {trend}",
                f"Momentum: {momentum:.4%}",
                f"Volatilidade: {volatility:.4%}",
                (
                    "Resultado: tendencia e momentum alinhados"
                    if aligned
                    else "Resultado: tendencia e momentum nao alinhados"
                ),
                f"Decisao: {decision}",
            ],
        }

    def _ma_rsi_candidate(self, row: object) -> dict[str, object]:
        short_average = float(getattr(row, "short_average", 0.0) or 0.0)
        long_average = float(getattr(row, "long_average", 0.0) or 0.0)
        rsi = float(getattr(row, "rsi", 50.0) or 50.0)
        confidence = float(getattr(row, "confidence", 0.0) or 0.0)
        if long_average <= 0:
            return {
                "heuristic": "MA_RSI_FILTER",
                "decision": "WAIT",
                "score": 0.0,
                "reason": "Medias indisponiveis.",
            }
        ma_distance = abs((short_average - long_average) / long_average)
        buy = short_average < long_average and rsi < 70.0
        sell = short_average > long_average and rsi > 30.0
        decision = "BUY" if buy else "SELL" if sell else "WAIT"
        score = confidence + min(ma_distance * 20.0, 0.20)
        if 35.0 <= rsi <= 65.0:
            score += 0.10
        return {
            "heuristic": "MA_RSI_FILTER",
            "decision": decision,
            "score": min(score if decision != "WAIT" else 0.0, 1.0),
            "reason": (
                "Cruzamento de medias com RSI em zona operacional."
                if decision != "WAIT"
                else "Medias e RSI nao formam contexto suficiente."
            ),
            "breakdown": {
                "Media Alignment": "30 / 30" if decision != "WAIT" else "0 / 30",
                "RSI": "20 / 20" if 35.0 <= rsi <= 65.0 else "10 / 20",
                "Distancia medias": f"{min(ma_distance * 20.0, 0.20) * 100:.0f} / 20",
                "Confianca base": f"{confidence * 100:.0f} / 100",
                "Total": f"{min(score if decision != 'WAIT' else 0.0, 1.0) * 100:.0f} / 100",
            },
            "diagnostics": [
                f"Media curta: {short_average:.5f}",
                f"Media longa: {long_average:.5f}",
                f"RSI: {rsi:.2f}",
                (
                    "Resultado: medias e RSI em zona operacional"
                    if decision != "WAIT"
                    else "Resultado: medias e RSI sem contexto suficiente"
                ),
                f"Decisao: {decision}",
            ],
        }

    def _rsi_reversal_candidate(self, row: object) -> dict[str, object]:
        rsi = float(getattr(row, "rsi", 50.0) or 50.0)
        confidence = float(getattr(row, "confidence", 0.0) or 0.0)
        if rsi <= 30.0:
            decision = "BUY"
            score = confidence + 0.12
            reason = "RSI em sobrevenda; leitura de reversao compradora."
        elif rsi >= 70.0:
            decision = "SELL"
            score = confidence + 0.12
            reason = "RSI em sobrecompra; leitura de reversao vendedora."
        else:
            decision = "WAIT"
            score = 0.0
            reason = "RSI sem extremo suficiente para reversao."
        return {
            "heuristic": "RSI_REVERSAL",
            "decision": decision,
            "score": min(score, 1.0),
            "reason": reason,
            "breakdown": {
                "RSI extremo": "30 / 30" if decision != "WAIT" else "0 / 30",
                "Confianca base": f"{confidence * 100:.0f} / 100",
                "Bonus reversao": "12 / 12" if decision != "WAIT" else "0 / 12",
                "Total": f"{min(score, 1.0) * 100:.0f} / 100",
            },
            "diagnostics": [
                f"RSI: {rsi:.2f}",
                reason,
                f"Decisao: {decision}",
            ],
        }

    def _find_mt5_forex_row(self, forex: object, pair: str) -> object | None:
        for row in list(getattr(forex, "pairs", []) or []):
            if str(getattr(row, "pair", "")) == pair:
                return row
        return None

    def _winner_model_configuration(
        self,
        configuration: ConfigurationData | None,
        model: str,
    ) -> dict[str, str]:
        if configuration is None:
            return {"Modelo": model, "Preset": "Default MT5"}
        return {
            "Modelo": model,
            "Preset": "Default MT5",
            "Media curta": str(configuration.mt5_safe_mode_fast_ma_period),
            "Media longa": str(configuration.mt5_safe_mode_slow_ma_period),
            "Momentum": str(configuration.mt5_safe_mode_momentum_period),
            "Volatilidade": str(configuration.mt5_safe_mode_volatility_period),
            "Volatilidade minima": str(
                configuration.mt5_safe_mode_volatility_low_threshold
            ),
            "RSI": str(configuration.mt5_safe_mode_rsi_period),
            "RSI sobrevenda": "30",
            "RSI sobrecompra": "70",
            "Candles": str(configuration.mt5_safe_mode_candles_loaded),
        }

    def _winner_research_configuration(
        self,
        configuration: ConfigurationData | None,
        source_row: object | None,
        best: DashboardMT5HeuristicResearchRowViewModel,
        best_scenario: DashboardMT5ScenarioViewModel | None = None,
    ) -> dict[str, str]:
        values = {
            "Modelo": best.recommended_heuristic,
            "Preset": "Default MT5",
            "Timeframe": str(getattr(source_row, "timeframe", best.timeframe)),
            "Candles": str(
                getattr(
                    source_row,
                    "configured_candles",
                    getattr(configuration, "mt5_safe_mode_candles_loaded", 0),
                )
                or 0
            ),
            "Simbolo": best.pair,
            "Ultima atualizacao": str(getattr(source_row, "last_update", "")),
            "Fonte": "MT5_SAFE_MODE",
            "Read only": "SIM",
        }
        if best_scenario is not None:
            values["Fonte"] = "MT5_RESEARCH_SCENARIO_RUNNER"
            values["Scenario status"] = best_scenario.status
            values["Scenario score"] = f"{best_scenario.score:.4f}"
            values = self._mt5_research_configuration_with_scenario_evidence(
                values,
                best_scenario,
            )
            for key, value in best_scenario.parameters.items():
                values[key] = str(value)
        return values

    def _mt5_research_configuration_with_scenario_evidence(
        self,
        values: dict[str, str],
        scenario: DashboardMT5ScenarioViewModel,
    ) -> dict[str, str]:
        enriched = dict(values)
        enriched["Confirmacao Historica"] = f"{scenario.lab_confidence:.4f}"
        enriched["Amostra Historica"] = str(scenario.lab_confidence_sample_size)
        enriched["Profit Factor Historico"] = (
            f"{scenario.lab_confidence_profit_factor:.4f}"
        )
        enriched["Expectancy Historica"] = (
            f"{scenario.lab_confidence_expectancy:.4f}"
        )
        enriched["Drawdown Historico"] = (
            f"{scenario.lab_confidence_max_drawdown:.4f}"
        )
        enriched["Fonte Confirmacao"] = scenario.lab_confidence_source
        enriched["ICT"] = f"{scenario.ict_score:.2f}"
        enriched["Classe ICT"] = scenario.ict_grade
        enriched["Uso ICT"] = scenario.ict_usage
        return enriched

    def _to_view_model_timeframe_optimizer(
        self,
        data: DashboardData,
    ) -> list[DashboardTimeframeOptimizationViewModel]:
        return [
            DashboardTimeframeOptimizationViewModel(
                symbol=result.symbol,
                best_timeframe=result.best_timeframe,
                selected_reason=result.selected_reason,
                candidates=[
                    self._to_view_model_timeframe_candidate(candidate)
                    for candidate in result.candidates
                ],
                rejected_candidates=[
                    self._to_view_model_timeframe_candidate(candidate)
                    for candidate in result.rejected_candidates
                ],
                is_research_only=result.is_research_only,
            )
            for result in data.timeframe_optimizer
        ]

    def _to_view_model_timeframe_candidate(
        self,
        candidate: object,
    ) -> DashboardTimeframeCandidateViewModel:
        return DashboardTimeframeCandidateViewModel(
            symbol=str(getattr(candidate, "symbol", "N/D")),
            timeframe=str(getattr(candidate, "timeframe", "N/D")),
            sample_size=int(getattr(candidate, "sample_size", 0) or 0),
            win_rate=float(getattr(candidate, "win_rate", 0.0) or 0.0),
            avg_return=float(getattr(candidate, "avg_return", 0.0) or 0.0),
            profit_factor=float(getattr(candidate, "profit_factor", 0.0) or 0.0),
            max_drawdown=float(getattr(candidate, "max_drawdown", 0.0) or 0.0),
            calibrated_confidence=float(
                getattr(candidate, "calibrated_confidence", 0.0) or 0.0
            ),
            rank_score=float(getattr(candidate, "rank_score", 0.0) or 0.0),
            rejection_reason=str(getattr(candidate, "rejection_reason", "")),
        )

    def _research_lab_dashboard_fields(self) -> dict[str, object]:
        """Monta campos do Research Lab para o DashboardData."""
        return {
            "research_lab_experiments": (
                self.research_lab_service.list_experiments()
            ),
            "last_research_experiment": (
                self.research_lab_service.last_experiment()
            ),
            "research_benchmarks": self.research_lab_service.list_benchmarks(),
            "benchmark_comparison": self.research_lab_service.last_comparison(),
            "parameter_grid_results": (
                self.research_lab_service.list_parameter_grid_results()
            ),
            "best_parameter_grid_result": (
                self.research_lab_service.best_parameter_grid_result()
            ),
            "benchmark_validations": self.research_lab_service.list_validations(),
            "last_benchmark_validation": (
                self.research_lab_service.last_validation()
            ),
            "available_research_strategies": (
                self.replay_service.list_available_strategies()
            ),
            "alpha001_status": self.get_alpha001_status(),
            "alpha001_research_report": self.get_alpha001_research_report(),
            "alpha001_dashboard_research": (
                self.research_lab_service.alpha001_dashboard_research_metrics()
            ),
            "alpha001_parameter_ranking": (
                self.research_lab_service.list_alpha001_parameter_ranking()
            ),
            "alpha001_research_summary": self.get_alpha001_research_summary(),
            "alpha001_robustness": self.get_alpha001_robustness(),
            "research_report": self.get_research_report(),
            "alpha001_paper_status": self.get_alpha001_paper_status(),
            "alpha001_paper_report": self.get_alpha001_paper_report(),
        }

    def _to_live_research_dashboard_data(
        self,
        live_data: LiveResearchData | None,
    ) -> LiveResearchDashboardData:
        if live_data is None:
            return LiveResearchDashboardData(
                history=self.list_live_research_history(),
                session_summary=self.get_live_research_session_summary(),
                signal_quality=self.list_live_research_signal_quality(),
            )

        strategy_results = list(live_data.strategy_results)
        last_result = strategy_results[-1] if strategy_results else None
        last_signal = (
            last_result.strategy_signal
            if last_result is not None
            else None
        )
        ingestion = live_data.ingestion_summary
        candles_ingested = (
            ingestion.inserted_candles
            if ingestion is not None
            else 1
        )
        return LiveResearchDashboardData(
            symbol=live_data.symbol,
            timeframe=live_data.timeframe,
            candles_ingested=candles_ingested,
            strategies_evaluated=len(strategy_results),
            strategy_signals=len(strategy_results),
            decision_contexts=len(
                [result.decision_context for result in strategy_results]
            ),
            last_decision=(
                getattr(last_signal, "decision", "N/D")
                if last_signal is not None
                else "N/D"
            ),
            last_confidence=(
                float(getattr(last_signal, "confidence", 0.0))
                if last_signal is not None
                else 0.0
            ),
            safety_status="READ ONLY",
            has_data=True,
            history=self.list_live_research_history(),
            session_summary=self.get_live_research_session_summary(),
            signal_quality=self.list_live_research_signal_quality(),
        )

    def _to_live_research_history_rows(
        self,
        records: list[LiveResearchSnapshotRecord],
    ) -> list[LiveResearchHistoryRow]:
        return [
            LiveResearchHistoryRow(
                timestamp=record.timestamp,
                symbol=record.symbol,
                timeframe=record.timeframe,
                decision=record.decision,
                confidence=record.confidence,
                strategy_signals=record.strategy_signals,
                decision_contexts=record.decision_contexts,
            )
            for record in records
        ]

    def _to_live_research_session_summary_data(
        self,
        summary: LiveResearchSessionSummary,
    ) -> LiveResearchSessionSummaryData:
        return LiveResearchSessionSummaryData(
            total_snapshots=summary.total_snapshots,
            buy_count=summary.buy_count,
            sell_count=summary.sell_count,
            wait_count=summary.wait_count,
            average_confidence=summary.average_confidence,
            highest_confidence=summary.highest_confidence,
            lowest_confidence=summary.lowest_confidence,
            last_decision=summary.last_decision,
            last_timestamp=summary.last_timestamp,
        )

    def _to_live_research_signal_quality_rows(
        self,
        rows: list[LiveResearchSignalQuality],
    ) -> list[LiveResearchSignalQualityRow]:
        return [
            LiveResearchSignalQualityRow(
                strategy_name=row.strategy_name,
                signal_count=row.signal_count,
                buy_count=row.buy_count,
                sell_count=row.sell_count,
                wait_count=row.wait_count,
                average_confidence=row.average_confidence,
                last_decision=row.last_decision,
            )
            for row in rows
        ]

    def update_configuration(self, **kwargs: object) -> ConfigurationData:
        """Atualiza configuracoes por meio da camada de aplicacao."""
        return self.configuration_service.update_configuration(**kwargs)

    def save_configuration_preset(self, name: str) -> None:
        """Salva preset de configuracao."""
        self.configuration_service.save_preset(name)

    def load_configuration_preset(self, name: str) -> ConfigurationData:
        """Carrega preset de configuracao."""
        return self.configuration_service.load_preset(name)

    def list_configuration_presets(self) -> list[str]:
        """Lista presets de configuracao."""
        return self.configuration_service.list_presets()

    def delete_configuration_preset(self, name: str) -> None:
        """Exclui preset de configuracao."""
        self.configuration_service.delete_preset(name)

    def load_demo_replay_candles(self) -> ReplayData:
        """Carrega candles demonstrativos para replay."""
        return self.replay_service.load_demo_candles()

    def load_historical_replay_csv(self, path: object) -> ReplayData:
        """Carrega dataset historico de replay pela fachada."""
        if self._is_uploaded_csv(path):
            return self._load_uploaded_replay_csv(path)
        return self.replay_service.load_historical_csv(path)

    def list_historical_datasets(self) -> list[HistoricalDatasetMetadata]:
        """Lista datasets historicos disponiveis pela fachada."""
        catalog = getattr(self, "historical_dataset_catalog", None)
        datasets: list[HistoricalDatasetMetadata] = []
        if catalog is None:
            catalog = getattr(self, "_historical_dataset_catalog", None)
        if catalog is not None and hasattr(catalog, "list_datasets"):
            datasets.extend(list(catalog.list_datasets()))
        datasets.extend(self._provider_historical_dataset_metadata())
        by_id = {dataset.dataset_id: dataset for dataset in datasets}
        return sorted(by_id.values(), key=lambda dataset: dataset.dataset_id)

    def _list_dataset_dashboard_data(self) -> list[ActiveDatasetDashboardData]:
        """Lista datasets disponiveis para observabilidade do dashboard."""
        records = self._provider_dataset_records()
        if not records:
            return []

        active_id = self._active_provider_dataset_id(records)
        datasets: list[ActiveDatasetDashboardData] = []
        for record in records:
            metadata = self._provider_metadata(record)
            datasets.append(
                self._active_dataset_data(
                    record=record,
                    metadata=metadata,
                    selected=self._dataset_id(metadata, record) == active_id,
                )
            )
        return datasets

    def _get_active_dataset_dashboard_data(
        self,
    ) -> ActiveDatasetDashboardData | None:
        """Retorna o dataset historico ativo exibido pelo dashboard."""
        datasets = self._list_dataset_dashboard_data()
        for dataset in datasets:
            if dataset.selected:
                return dataset
        return datasets[0] if datasets else None

    def _get_dataset_profile_data(self) -> DatasetProfileData | None:
        """Retorna perfil quantitativo do dataset historico ativo."""
        metadata = self._active_historical_dataset_metadata()
        if metadata is None:
            return None
        try:
            dataset = self._load_historical_dataset_by_metadata(metadata)
        except ValueError:
            return None
        if dataset.is_empty or len(dataset.candles) < 2:
            return None
        return self._dataset_profile_from_dataset(metadata, dataset)

    def _active_historical_dataset_metadata(
        self,
    ) -> HistoricalDatasetMetadata | None:
        active = self._get_active_dataset_dashboard_data()
        if active is None:
            return None
        for dataset in self.list_historical_datasets():
            if dataset.dataset_id == active.dataset_id:
                return dataset
        return None

    def _load_historical_dataset_by_metadata(
        self,
        metadata: HistoricalDatasetMetadata,
    ) -> HistoricalDataset:
        source = self._selected_historical_dataset_source(metadata)
        dataset = self.historical_data_provider.load(
            source,
            symbol=metadata.ativo,
            timeframe=metadata.timeframe,
        )
        if dataset.is_empty:
            raise ValueError(self._historical_dataset_load_error())
        return dataset

    def _dataset_profile_from_dataset(
        self,
        metadata: HistoricalDatasetMetadata,
        dataset: HistoricalDataset,
    ) -> DatasetProfileData:
        candles = list(dataset.candles)
        closes = [float(candle.fechamento) for candle in candles]
        volumes = [int(candle.volume) for candle in candles]
        returns = self._daily_returns(candles)
        cumulative_returns = self._cumulative_returns(closes)
        max_drawdown = self._max_dataset_drawdown(closes)
        best_index, best_return = self._best_return(returns)
        worst_index, worst_return = self._worst_return(returns)
        quality_status = self._dataset_quality_label(metadata)

        return DatasetProfileData(
            asset=metadata.ativo,
            timeframe=metadata.timeframe,
            period=f"{dataset.start_date} -> {dataset.end_date}",
            candles=dataset.total_candles,
            initial_price=closes[0],
            final_price=closes[-1],
            accumulated_return=cumulative_returns[-1],
            annualized_return=self._annualized_return(closes, returns),
            annualized_volatility=self._annualized_volatility(returns),
            max_drawdown=max_drawdown,
            best_day=self._return_day_label(candles, best_index),
            best_day_return=best_return,
            worst_day=self._return_day_label(candles, worst_index),
            worst_day_return=worst_return,
            positive_days=len([value for value in returns if value > 0]),
            negative_days=len([value for value in returns if value < 0]),
            average_volume=sum(volumes) / len(volumes),
            max_volume=max(volumes),
            quality_status=quality_status,
            price_curve=[
                DatasetProfilePoint(label=candle.data, value=float(candle.fechamento))
                for candle in candles
            ],
            accumulated_return_curve=[
                DatasetProfilePoint(label=candle.data, value=value)
                for candle, value in zip(candles, cumulative_returns)
            ],
            daily_return_histogram=self._return_histogram(returns),
            volume_curve=[
                DatasetProfilePoint(label=candle.data, value=float(candle.volume))
                for candle in candles
            ],
        )

    def _daily_returns(self, candles: list[object]) -> list[float]:
        returns: list[float] = []
        for previous, current in zip(candles, candles[1:]):
            previous_close = float(getattr(previous, "fechamento", 0.0))
            current_close = float(getattr(current, "fechamento", 0.0))
            if previous_close <= 0:
                returns.append(0.0)
            else:
                returns.append((current_close / previous_close) - 1.0)
        return returns

    def _cumulative_returns(self, closes: list[float]) -> list[float]:
        initial_price = closes[0]
        if initial_price <= 0:
            return [0.0 for _ in closes]
        return [(close / initial_price) - 1.0 for close in closes]

    def _max_dataset_drawdown(self, closes: list[float]) -> float:
        max_drawdown = 0.0
        peak = closes[0]
        for close in closes:
            peak = max(peak, close)
            if peak <= 0:
                continue
            drawdown = (close / peak) - 1.0
            max_drawdown = min(max_drawdown, drawdown)
        return abs(max_drawdown)

    def _annualized_return(self, closes: list[float], returns: list[float]) -> float:
        initial_price = closes[0]
        final_price = closes[-1]
        periods = len(returns)
        if initial_price <= 0 or final_price <= 0 or periods <= 0:
            return 0.0
        return (final_price / initial_price) ** (252 / periods) - 1.0

    def _annualized_volatility(self, returns: list[float]) -> float:
        if len(returns) < 2:
            return 0.0
        average = sum(returns) / len(returns)
        variance = sum((value - average) ** 2 for value in returns)
        variance = variance / (len(returns) - 1)
        return math.sqrt(variance) * math.sqrt(252)

    def _best_return(self, returns: list[float]) -> tuple[int, float]:
        if not returns:
            return 0, 0.0
        index, value = max(enumerate(returns), key=lambda item: item[1])
        return index + 1, value

    def _worst_return(self, returns: list[float]) -> tuple[int, float]:
        if not returns:
            return 0, 0.0
        index, value = min(enumerate(returns), key=lambda item: item[1])
        return index + 1, value

    def _return_day_label(self, candles: list[object], index: int) -> str:
        if not candles:
            return "N/D"
        safe_index = max(0, min(index, len(candles) - 1))
        return str(getattr(candles[safe_index], "data", "N/D"))

    def _return_histogram(
        self,
        returns: list[float],
        buckets: int = 12,
    ) -> list[DatasetProfilePoint]:
        if not returns:
            return []
        minimum = min(returns)
        maximum = max(returns)
        if minimum == maximum:
            return [DatasetProfilePoint(label=self._percent_label(minimum), value=len(returns))]
        width = (maximum - minimum) / buckets
        counts = [0 for _ in range(buckets)]
        for value in returns:
            index = min(int((value - minimum) / width), buckets - 1)
            counts[index] += 1
        points: list[DatasetProfilePoint] = []
        for index, count in enumerate(counts):
            start = minimum + index * width
            end = start + width
            label = f"{self._percent_label(start)} a {self._percent_label(end)}"
            points.append(DatasetProfilePoint(label=label, value=float(count)))
        return points

    def _percent_label(self, value: float) -> str:
        return f"{value * 100:.2f}%"

    def _dataset_quality_label(self, metadata: HistoricalDatasetMetadata) -> str:
        status = self._historical_dataset_quality_status_or_provider(metadata)
        if status is None:
            return "N/D"
        return status.quality_status

    def _provider_dataset_records(self) -> list[object]:
        provider = getattr(self, "historical_data_provider", None)
        list_datasets = getattr(provider, "list_datasets", None)
        if not callable(list_datasets):
            return []
        try:
            return list(list_datasets())
        except (OSError, ValueError, TypeError):
            return []

    def _provider_metadata(self, record: object) -> dict[str, Any]:
        provider = getattr(self, "historical_data_provider", None)
        get_metadata = getattr(provider, "get_metadata", None)
        if not callable(get_metadata):
            return {}
        try:
            metadata = get_metadata(
                getattr(record, "symbol", ""),
                getattr(record, "timeframe", ""),
                getattr(record, "period", ""),
            )
        except (OSError, ValueError, TypeError):
            return {}
        return metadata if isinstance(metadata, dict) else {}

    def _provider_historical_dataset_metadata(
        self,
    ) -> list[HistoricalDatasetMetadata]:
        datasets: list[HistoricalDatasetMetadata] = []
        for record in self._provider_dataset_records():
            metadata = self._provider_metadata(record)
            dataset = HistoricalDatasetMetadata(
                dataset_id=self._dataset_id(metadata, record),
                ativo=self._asset_from_metadata(metadata),
                timeframe=self._metadata_text(metadata, "timeframe")
                or str(getattr(record, "timeframe", "N/D")),
                start_date=(
                    self._metadata_text(metadata, "first_date")
                    or self._metadata_text(metadata, "first_timestamp")
                    or "N/D"
                ),
                end_date=(
                    self._metadata_text(metadata, "last_date")
                    or self._metadata_text(metadata, "last_timestamp")
                    or "N/D"
                ),
                estimated_candles=self._candle_count(metadata) or 0,
                provider="HistoricalDataProvider",
            )
            datasets.append(dataset)
        return datasets

    def _historical_dataset_quality_status_or_provider(
        self,
        dataset: HistoricalDatasetMetadata,
    ) -> HistoricalDatasetQualityStatus | None:
        status = self.historical_dataset_quality_repository.get(
            dataset.dataset_id
        )
        if status is not None:
            return status
        for record in self._provider_dataset_records():
            metadata = self._provider_metadata(record)
            if self._dataset_id(metadata, record) != dataset.dataset_id:
                continue
            if not self._dataset_status(metadata).upper().startswith("CERTIFIED"):
                return None
            return HistoricalDatasetQualityStatus(
                dataset_id=dataset.dataset_id,
                ativo=dataset.ativo,
                timeframe=dataset.timeframe,
                provider=dataset.provider,
                start_date=dataset.start_date,
                end_date=dataset.end_date,
                total_candles=dataset.estimated_candles,
                quality_status="APPROVED",
                errors=[],
                last_validated_at=(
                    self._metadata_text(metadata, "imported_at")
                    or self._metadata_text(metadata, "updated_at")
                    or None
                ),
            )
        return None

    def _active_provider_dataset_id(self, records: list[object]) -> str | None:
        selected_id = self.selected_historical_dataset_id
        ranked: list[tuple[int, str]] = []
        for record in records:
            metadata = self._provider_metadata(record)
            dataset_id = self._dataset_id(metadata, record)
            if selected_id and selected_id == dataset_id:
                return dataset_id
            ranked.append((self._dataset_priority(metadata), dataset_id))
        if not ranked:
            return None
        return max(ranked, key=lambda item: item[0])[1]

    def _dataset_priority(self, metadata: dict[str, Any]) -> int:
        status = self._metadata_text(metadata, "quality_status").upper()
        readiness = self._metadata_text(metadata, "readiness_status").upper()
        asset = self._asset_from_metadata(metadata).upper()
        candles = self._candle_count(metadata) or 0
        priority = min(candles, 999_999)
        if readiness.startswith("VALIDATED"):
            priority += 1_000_000
        if status.startswith("CERTIFIED"):
            priority += 2_000_000
        if asset == "PETR4" and status.startswith("CERTIFIED"):
            priority += 3_000_000
        return priority

    def _active_dataset_data(
        self,
        record: object,
        metadata: dict[str, Any],
        selected: bool,
    ) -> ActiveDatasetDashboardData:
        status = self._dataset_status(metadata)
        certification = self._dataset_certification(metadata)
        return ActiveDatasetDashboardData(
            asset=self._asset_from_metadata(metadata),
            timeframe=self._metadata_text(metadata, "timeframe")
            or str(getattr(record, "timeframe", "N/D")),
            source=self._source_label(metadata),
            provider="HistoricalDataProvider",
            dataset_id=self._dataset_id(metadata, record),
            status=status,
            period=self._period_from_metadata(metadata),
            candles=self._candle_count(metadata),
            last_update=self._metadata_text(metadata, "imported_at")
            or self._metadata_text(metadata, "updated_at")
            or "N/D",
            checksum=self._checksum_from_metadata_or_file(metadata, record),
            metadata_version=self._metadata_text(metadata, "metadata_version")
            or self._metadata_text(metadata, "version")
            or "N/D",
            dataset_certification=certification,
            replay_status=self._readiness_status(certification, "Replay"),
            research_status=self._readiness_status(certification, "Research Lab"),
            architecture_status="OK",
            selected=selected,
        )

    def _dataset_id(self, metadata: dict[str, Any], record: object) -> str:
        dataset_id = self._metadata_text(metadata, "dataset_id")
        if dataset_id:
            return dataset_id
        return "_".join(
            str(getattr(record, name, "unknown"))
            for name in ("symbol", "timeframe", "period")
        )

    def _asset_from_metadata(self, metadata: dict[str, Any]) -> str:
        asset = self._metadata_text(metadata, "asset")
        if asset:
            return asset
        symbol = self._metadata_text(metadata, "symbol")
        if symbol:
            return symbol.split(".")[0]
        return "N/D"

    def _source_label(self, metadata: dict[str, Any]) -> str:
        source = self._metadata_text(metadata, "source")
        labels = {
            "YAHOO_FINANCE_CHART_API": "Yahoo Finance",
        }
        return labels.get(source, source or "N/D")

    def _dataset_status(self, metadata: dict[str, Any]) -> str:
        return (
            self._metadata_text(metadata, "quality_status")
            or self._metadata_text(metadata, "readiness_status")
            or "N/D"
        )

    def _dataset_certification(self, metadata: dict[str, Any]) -> str:
        status = self._metadata_text(metadata, "quality_status").upper()
        asset = self._asset_from_metadata(metadata).upper()
        if asset == "PETR4" and status.startswith("CERTIFIED"):
            return "PETR4_DATASET_CERTIFIED_FOR_QUANTITATIVE_RESEARCH"
        if status.startswith("CERTIFIED"):
            return "CERTIFIED_FOR_QUANTITATIVE_RESEARCH"
        return self._metadata_text(metadata, "readiness_status") or "N/D"

    def _period_from_metadata(self, metadata: dict[str, Any]) -> str:
        start = (
            self._metadata_text(metadata, "first_date")
            or self._metadata_text(metadata, "first_timestamp")
            or "N/D"
        )
        end = (
            self._metadata_text(metadata, "last_date")
            or self._metadata_text(metadata, "last_timestamp")
            or "N/D"
        )
        return f"{start} -> {end}"

    def _candle_count(self, metadata: dict[str, Any]) -> int | None:
        value = (
            metadata.get("record_count")
            if metadata.get("record_count") is not None
            else metadata.get("candle_count")
        )
        if isinstance(value, bool):
            return None
        if isinstance(value, int):
            return value
        if isinstance(value, str) and value.isdigit():
            return int(value)
        return None

    def _checksum_from_metadata_or_file(
        self,
        metadata: dict[str, Any],
        record: object,
    ) -> str:
        checksum = self._metadata_text(metadata, "dataset_hash")
        if checksum:
            return checksum
        checksum_path = Path(str(getattr(record, "path", ""))) / "checksum.sha256"
        try:
            first_line = checksum_path.read_text(encoding="utf-8").splitlines()[0]
        except (OSError, IndexError):
            return "N/D"
        return first_line.split()[0] if first_line.strip() else "N/D"

    def _readiness_status(self, certification: str, target: str) -> str:
        if "CERTIFIED" in certification or "VALIDATED" in certification:
            return f"Pronto para {target}"
        return "N/D"

    def _metadata_text(self, metadata: dict[str, Any], key: str) -> str:
        value = metadata.get(key)
        return "" if value is None else str(value)

    def select_historical_dataset(
        self,
        dataset_id: str,
    ) -> HistoricalDatasetMetadata:
        """Seleciona um dataset historico sem executar fluxos."""
        metadata = self._get_historical_dataset_metadata(dataset_id)
        if metadata is None:
            raise ValueError(f"Dataset historico nao encontrado: {dataset_id}")
        object.__setattr__(self, "selected_historical_dataset_id", dataset_id)
        return metadata

    def get_selected_historical_dataset_id(self) -> str | None:
        """Retorna o identificador do dataset historico selecionado."""
        return self.selected_historical_dataset_id or self._default_dataset_id()

    def get_selected_historical_dataset(
        self,
    ) -> HistoricalDatasetMetadata | None:
        """Retorna metadados do dataset historico selecionado."""
        dataset_id = self.get_selected_historical_dataset_id()
        if dataset_id is None:
            return None
        return self._get_historical_dataset_metadata(dataset_id)

    def _default_dataset_id(self) -> str | None:
        active = self._get_active_dataset_dashboard_data()
        return None if active is None else active.dataset_id

    def _get_historical_dataset_metadata(
        self,
        dataset_id: str,
    ) -> HistoricalDatasetMetadata | None:
        for metadata in self.list_historical_datasets():
            if metadata.dataset_id == dataset_id:
                return metadata
        return None

    def get_selected_historical_dataset_quality_status(
        self,
    ) -> HistoricalDatasetQualityStatus | None:
        """Consulta ultimo status de qualidade conhecido do dataset ativo."""
        metadata = self.get_selected_historical_dataset()
        if metadata is None:
            return None
        return self.historical_dataset_quality_repository.get(
            metadata.dataset_id,
        )

    def list_historical_dataset_quality_validations(
        self,
        dataset_id: str,
    ) -> list[HistoricalDatasetQualityValidationRecord]:
        """Consulta historico de validacoes de qualidade por dataset."""
        return self.historical_dataset_quality_repository.list_validations(
            dataset_id,
        )

    def get_historical_dataset_health_summary(
        self,
    ) -> HistoricalDatasetHealthSummary:
        """Consolida saude geral dos datasets historicos catalogados."""
        datasets = self.list_historical_datasets()
        statuses = [
            self._historical_dataset_quality_status_or_provider(dataset)
            for dataset in datasets
        ]
        known_statuses = [status for status in statuses if status is not None]
        approved = [
            status
            for status in known_statuses
            if status.quality_status == "APPROVED"
        ]
        rejected = [
            status
            for status in known_statuses
            if status.quality_status == "REJECTED"
        ]
        return HistoricalDatasetHealthSummary(
            total_datasets=len(datasets),
            total_validated=len(known_statuses),
            total_approved=len(approved),
            total_rejected=len(rejected),
            total_unvalidated=len(datasets) - len(known_statuses),
            last_validation_at=self._last_validation_at(known_statuses),
        )

    def list_data_readiness_gate_logs(self) -> list[DataReadinessGateLog]:
        """Lista auditoria das avaliacoes do Data Readiness Gate."""
        return self.data_readiness_gate_logger.list_logs()

    def get_data_readiness_gate_metrics(self) -> DataReadinessGateMetrics:
        """Consolida metricas de auditoria do Data Readiness Gate."""
        logs = self.list_data_readiness_gate_logs()
        blocked_logs = [log for log in logs if log.decision == "BLOCKED"]
        last_blocked = self._last_gate_log(blocked_logs)
        return DataReadinessGateMetrics(
            total_evaluations=len(logs),
            total_allowed=len([log for log in logs if log.decision == "ALLOWED"]),
            total_blocked=len(blocked_logs),
            total_replay_evaluations=len(
                [log for log in logs if log.requested_action == "REPLAY"]
            ),
            total_research_evaluations=len(
                [log for log in logs if log.requested_action == "RESEARCH"]
            ),
            last_blocked_dataset_id=(
                None if last_blocked is None else last_blocked.dataset_id
            ),
            last_block_reason=(
                None if last_blocked is None
                else self._gate_log_reason(last_blocked)
            ),
            last_evaluation_at=self._last_gate_evaluation_at(logs),
        )

    def get_historical_provider_metrics(
        self,
    ) -> dict[str, dict[str, object]]:
        """Consolida saude e auditoria de datasets por provider historico."""
        empty_metrics = self._empty_historical_provider_metrics()

        provider_metrics_service = getattr(
            self,
            "historical_provider_metrics_service",
            None,
        )
        if provider_metrics_service is None:
            provider_metrics_service = getattr(
                self,
                "_historical_provider_metrics_service",
                None,
            )
        if provider_metrics_service is not None and hasattr(
            provider_metrics_service,
            "get_metrics",
        ):
            return provider_metrics_service.get_metrics()

        try:
            datasets = self.list_historical_datasets()
            statuses = [
                self._historical_dataset_quality_status_or_provider(dataset)
                for dataset in datasets
            ]
            known_statuses = [
                status for status in statuses if status is not None
            ]
            logs = self.list_data_readiness_gate_logs()
            providers = self._historical_provider_names(
                datasets,
                known_statuses,
                logs,
            )
            return {
                provider: self._historical_provider_metrics_dict(
                    self._historical_provider_metrics(
                        provider,
                        datasets,
                        known_statuses,
                        logs,
                    )
                )
                for provider in providers
            }
        except AttributeError:
            return {
                "csv": dict(empty_metrics),
                "parquet": dict(empty_metrics),
                "duckdb": dict(empty_metrics),
            }

    def get_selected_historical_dataset_readiness(
        self,
    ) -> HistoricalDatasetReadiness:
        """Classifica prontidao do dataset selecionado."""
        metadata = self.get_selected_historical_dataset()
        if metadata is None:
            raise ValueError("Nenhum dataset historico selecionado.")
        try:
            status = self.historical_dataset_quality_repository.get(
                metadata.dataset_id,
            )
            validations = (
                self.historical_dataset_quality_repository.list_validations(
                    metadata.dataset_id,
                )
            )
        except OSError as exc:
            return HistoricalDatasetReadiness(
                dataset_id=metadata.dataset_id,
                readiness="READINESS_UNAVAILABLE",
                reasons=[
                    "Arquivo de qualidade historica indisponivel para leitura.",
                    str(exc),
                ],
            )
        latest_validation = self._latest_validation(validations)
        if status is None and latest_validation is None:
            provider_readiness = self._readiness_from_provider_metadata(
                metadata.dataset_id
            )
            if provider_readiness is not None:
                return provider_readiness
        if status is None and latest_validation is None:
            return HistoricalDatasetReadiness(
                dataset_id=metadata.dataset_id,
                readiness="NOT_VALIDATED",
                reasons=["Dataset historico ainda nao validado."],
            )
        if latest_validation is None:
            return self._readiness_from_status(metadata.dataset_id, status)
        return self._readiness_from_validation(latest_validation)

    def load_selected_historical_dataset_to_replay(self) -> ReplayData:
        """Carrega Replay com o dataset historico selecionado."""
        self._ensure_selected_dataset_readiness(
            allowed={"READY_FOR_REPLAY", "READY_FOR_REPLAY_AND_RESEARCH"},
            action="REPLAY",
            workflow="Replay",
        )
        metadata = self.get_selected_historical_dataset()
        dataset = self._load_selected_historical_dataset()
        report = self._quality_report(metadata, dataset)
        self._persist_historical_dataset_quality(metadata, report)
        self._validate_historical_dataset_quality(report)
        return self.replay_service.load_historical_dataset(dataset)

    def list_available_replay_strategies(self) -> list[str]:
        """Lista estrategias registradas disponiveis para o Replay."""
        return self.replay_service.list_available_strategies()

    def get_active_replay_strategy_name(self) -> str:
        """Retorna a estrategia realmente executada pelo Replay."""
        return self.replay_service.get_active_strategy_name()

    def select_replay_strategy(self, strategy_name: str) -> ReplayData:
        """Seleciona a estrategia executada pelo Replay pela fachada."""
        return self.replay_service.select_strategy(strategy_name)

    def run_selected_historical_dataset_research_experiment(
        self,
        strategy_name: str = "alpha001_iorb",
        stop_points: float = 50.0,
        target_points: float = 100.0,
    ) -> ResearchExperimentData:
        """Executa Research Lab com o dataset historico selecionado."""
        self._ensure_selected_dataset_readiness(
            allowed={"READY_FOR_RESEARCH", "READY_FOR_REPLAY_AND_RESEARCH"},
            action="RESEARCH",
            workflow="Research Lab",
        )
        metadata = self.get_selected_historical_dataset()
        if metadata is None:
            raise ValueError("Nenhum dataset historico selecionado.")
        dataset = self._load_selected_historical_dataset()
        report = self._quality_report(metadata, dataset)
        self._persist_historical_dataset_quality(metadata, report)
        self._validate_historical_dataset_quality(report)
        source = self._selected_historical_dataset_source(metadata)
        return self.research_lab_service.run_historical_data_experiment(
            source=source,
            experiment_name=metadata.dataset_id,
            strategy_name=strategy_name,
            stop_points=stop_points,
            target_points=target_points,
            symbol=metadata.ativo,
            timeframe=metadata.timeframe,
        )

    def analyze_selected_historical_dataset_quality(
        self,
    ) -> HistoricalDatasetQualityReport:
        """Analisa qualidade do dataset historico selecionado."""
        metadata = self.get_selected_historical_dataset()
        dataset = self._load_selected_historical_dataset()
        report = self._quality_report(metadata, dataset)
        self._persist_historical_dataset_quality(metadata, report)
        return report

    def _quality_report(
        self,
        metadata: HistoricalDatasetMetadata | None,
        dataset: HistoricalDataset,
    ) -> HistoricalDatasetQualityReport:
        """Monta relatorio de qualidade a partir do dataset resolvido."""
        if metadata is None:
            raise ValueError("Nenhum dataset historico selecionado.")
        if dataset.is_empty:
            raise ValueError(self._historical_dataset_load_error())
        return HistoricalDatasetQualityReport(
            dataset_id=metadata.dataset_id,
            total_candles=dataset.total_candles,
            start_datetime=dataset.start_date,
            end_datetime=dataset.end_date,
            invalid_ohlc_candles=self._invalid_ohlc_candles(dataset.candles),
            invalid_volume_candles=self._invalid_volume_candles(dataset.candles),
            temporal_gaps=self._temporal_gaps(
                dataset.candles,
                metadata.timeframe,
            ),
            duplicate_timestamps=self._duplicate_timestamps(dataset.candles),
        )

    def _validate_historical_dataset_quality(
        self,
        report: HistoricalDatasetQualityReport,
    ) -> None:
        """Bloqueia execucao quando a qualidade minima nao for atendida."""
        issues = self._quality_blocking_errors(report)
        if not issues:
            return
        gap_notice = ""
        if report.temporal_gaps > 0:
            gap_notice = (
                f" Gaps temporais reportados: {report.temporal_gaps}."
            )
        raise ValueError(
            "Dataset historico reprovado no gate de qualidade: "
            + "; ".join(issues)
            + "."
            + gap_notice
        )

    def _persist_historical_dataset_quality(
        self,
        metadata: HistoricalDatasetMetadata | None,
        report: HistoricalDatasetQualityReport,
    ) -> None:
        """Persiste ultimo status conhecido sem armazenar candles."""
        if metadata is None:
            return
        status = HistoricalDatasetQualityStatus(
            dataset_id=metadata.dataset_id,
            ativo=metadata.ativo,
            timeframe=metadata.timeframe,
            provider=metadata.provider,
            start_date=report.start_datetime,
            end_date=report.end_datetime,
            total_candles=report.total_candles,
            quality_status=self._quality_status(report),
            errors=self._quality_findings(report),
            last_validated_at=datetime.now().isoformat(timespec="seconds"),
        )
        self.historical_dataset_quality_repository.save(status)
        self.historical_dataset_quality_repository.append_validation(
            HistoricalDatasetQualityValidationRecord(
                dataset_id=metadata.dataset_id,
                validated_at=status.last_validated_at,
                quality_status=status.quality_status,
                total_candles=report.total_candles,
                invalid_ohlc_candles=report.invalid_ohlc_candles,
                invalid_volume_candles=report.invalid_volume_candles,
                temporal_gaps=report.temporal_gaps,
                duplicate_timestamps=report.duplicate_timestamps,
                messages=status.errors,
            )
        )

    def _quality_status(self, report: HistoricalDatasetQualityReport) -> str:
        if self._quality_blocking_errors(report):
            return "REJECTED"
        return "APPROVED"

    def _latest_validation(
        self,
        validations: list[HistoricalDatasetQualityValidationRecord],
    ) -> HistoricalDatasetQualityValidationRecord | None:
        if not validations:
            return None
        return max(validations, key=lambda record: record.validated_at)

    def _ensure_selected_dataset_readiness(
        self,
        allowed: set[str],
        action: str,
        workflow: str,
    ) -> None:
        readiness = self.get_selected_historical_dataset_readiness()
        decision = "ALLOWED" if readiness.readiness in allowed else "BLOCKED"
        self._log_data_readiness_gate(readiness, action, decision)
        if readiness.readiness in allowed:
            return
        reasons = "; ".join(readiness.reasons) or "sem motivo detalhado"
        raise ValueError(
            f"Dataset historico bloqueado para {workflow}: "
            f"{readiness.readiness}. Motivos: {reasons}"
        )

    def _log_data_readiness_gate(
        self,
        readiness: HistoricalDatasetReadiness,
        action: str,
        decision: str,
    ) -> None:
        metadata = self.get_selected_historical_dataset()
        provider = "unknown" if metadata is None else metadata.provider
        self.data_readiness_gate_logger.log(
            DataReadinessGateLog(
                dataset_id=readiness.dataset_id,
                evaluated_at=datetime.now().isoformat(timespec="seconds"),
                requested_action=action,
                readiness_status=readiness.readiness,
                decision=decision,
                provider=provider,
                reasons=list(readiness.reasons),
            )
        )

    def _last_gate_log(
        self,
        logs: list[DataReadinessGateLog],
    ) -> DataReadinessGateLog | None:
        if not logs:
            return None
        return max(logs, key=lambda log: log.evaluated_at)

    def _last_gate_evaluation_at(
        self,
        logs: list[DataReadinessGateLog],
    ) -> str | None:
        last_log = self._last_gate_log(logs)
        if last_log is None:
            return None
        return last_log.evaluated_at

    def _historical_provider_names(
        self,
        datasets: list[HistoricalDatasetMetadata],
        statuses: list[HistoricalDatasetQualityStatus],
        logs: list[DataReadinessGateLog],
    ) -> list[str]:
        default_providers = ["csv", "parquet", "duckdb"]
        providers = set(default_providers)
        providers.update(
            self._normalize_provider(dataset.provider) for dataset in datasets
        )
        providers.update(
            self._normalize_provider(status.provider) for status in statuses
        )
        providers.update(self._normalize_provider(log.provider) for log in logs)
        providers.discard("")
        providers.discard("unknown")
        extra_providers = sorted(
            provider
            for provider in providers
            if provider not in default_providers
        )
        return [
            provider
            for provider in default_providers
            if provider in providers
        ] + extra_providers

    def _historical_provider_metrics(
        self,
        provider: str,
        datasets: list[HistoricalDatasetMetadata],
        statuses: list[HistoricalDatasetQualityStatus],
        logs: list[DataReadinessGateLog],
    ) -> HistoricalProviderMetrics:
        provider_datasets = [
            dataset
            for dataset in datasets
            if self._normalize_provider(dataset.provider) == provider
        ]
        dataset_ids = {dataset.dataset_id for dataset in provider_datasets}
        provider_statuses = [
            status
            for status in statuses
            if status.dataset_id in dataset_ids
            and self._normalize_provider(status.provider) == provider
        ]
        provider_logs = [
            log
            for log in logs
            if self._normalize_provider(log.provider) == provider
        ]
        approved_statuses = [
            status
            for status in provider_statuses
            if status.quality_status == "APPROVED"
        ]
        rejected_statuses = [
            status
            for status in provider_statuses
            if status.quality_status == "REJECTED"
        ]
        allowed_logs = [log for log in provider_logs if log.decision == "ALLOWED"]
        blocked_logs = [log for log in provider_logs if log.decision == "BLOCKED"]
        return HistoricalProviderMetrics(
            provider=provider,
            total_datasets=len(provider_datasets),
            total_validated=len(provider_statuses),
            total_approved=len(approved_statuses),
            total_rejected=len(rejected_statuses),
            total_unvalidated=len(provider_datasets) - len(provider_statuses),
            total_gate_evaluations=len(provider_logs),
            total_allowed=len(allowed_logs),
            total_blocked=len(blocked_logs),
            last_validation_at=self._last_validation_at(provider_statuses),
            last_gate_evaluation_at=self._last_gate_evaluation_at(provider_logs),
        )

    def _historical_provider_metrics_dict(
        self,
        metric: HistoricalProviderMetrics,
    ) -> dict[str, object]:
        return {
            "total_datasets": metric.total_datasets,
            "validated_datasets": metric.total_validated,
            "approved_datasets": metric.total_approved,
            "rejected_datasets": metric.total_rejected,
            "not_validated_datasets": metric.total_unvalidated,
            "gate_evaluations": metric.total_gate_evaluations,
            "allowed": metric.total_allowed,
            "blocked": metric.total_blocked,
            "last_validation_at": metric.last_validation_at,
            "last_gate_evaluation_at": metric.last_gate_evaluation_at,
        }

    def _empty_historical_provider_metrics(self) -> dict[str, object]:
        return {
            "total_datasets": 0,
            "validated_datasets": 0,
            "approved_datasets": 0,
            "rejected_datasets": 0,
            "not_validated_datasets": 0,
            "gate_evaluations": 0,
            "allowed": 0,
            "blocked": 0,
            "last_validation_at": None,
            "last_gate_evaluation_at": None,
        }

    def _normalize_provider(self, provider: str | None) -> str:
        if provider is None:
            return ""
        return provider.strip().lower()

    def _gate_log_reason(self, log: DataReadinessGateLog) -> str | None:
        if not log.reasons:
            return None
        return "; ".join(log.reasons)

    def _readiness_from_status(
        self,
        dataset_id: str,
        status: HistoricalDatasetQualityStatus | None,
    ) -> HistoricalDatasetReadiness:
        if status is None:
            return HistoricalDatasetReadiness(
                dataset_id=dataset_id,
                readiness="NOT_VALIDATED",
                reasons=["Dataset historico ainda nao validado."],
            )
        if status.quality_status == "REJECTED" or status.errors:
            return HistoricalDatasetReadiness(
                dataset_id=dataset_id,
                readiness="NOT_READY",
                reasons=list(status.errors),
            )
        if status.total_candles <= 0:
            return HistoricalDatasetReadiness(
                dataset_id=dataset_id,
                readiness="NOT_READY",
                reasons=["Dataset historico sem candles suficientes."],
            )
        if status.total_candles == 1:
            return HistoricalDatasetReadiness(
                dataset_id=dataset_id,
                readiness="READY_FOR_REPLAY",
                reasons=["Amostra insuficiente para Research Lab."],
            )
        return HistoricalDatasetReadiness(
            dataset_id=dataset_id,
            readiness="READY_FOR_REPLAY_AND_RESEARCH",
            reasons=[],
        )

    def _readiness_from_validation(
        self,
        validation: HistoricalDatasetQualityValidationRecord,
    ) -> HistoricalDatasetReadiness:
        critical_errors = self._readiness_critical_errors(validation)
        if critical_errors:
            return HistoricalDatasetReadiness(
                dataset_id=validation.dataset_id,
                readiness="NOT_READY",
                reasons=critical_errors,
            )
        if validation.total_candles == 1:
            return HistoricalDatasetReadiness(
                dataset_id=validation.dataset_id,
                readiness="READY_FOR_REPLAY",
                reasons=["Amostra insuficiente para Research Lab."],
            )
        if validation.temporal_gaps > 0:
            return HistoricalDatasetReadiness(
                dataset_id=validation.dataset_id,
                readiness="READY_FOR_RESEARCH",
                reasons=[
                    f"{validation.temporal_gaps} gap(s) temporal(is) reportado(s)."
                ],
            )
        return HistoricalDatasetReadiness(
            dataset_id=validation.dataset_id,
            readiness="READY_FOR_REPLAY_AND_RESEARCH",
            reasons=[],
        )

    def _readiness_critical_errors(
        self,
        validation: HistoricalDatasetQualityValidationRecord,
    ) -> list[str]:
        issues = []
        if validation.quality_status == "REJECTED":
            issues.extend(validation.messages)
        if validation.total_candles <= 0:
            issues.append("Dataset historico sem candles suficientes.")
        if validation.invalid_ohlc_candles > 0:
            issues.append(
                f"{validation.invalid_ohlc_candles} candle(s) com OHLC invalido."
            )
        if validation.invalid_volume_candles > 0:
            issues.append(
                f"{validation.invalid_volume_candles} candle(s) com volume invalido."
            )
        if validation.duplicate_timestamps > 0:
            issues.append(
                f"{validation.duplicate_timestamps} timestamp(s) duplicado(s)."
            )
        return list(dict.fromkeys(issues))

    def _last_validation_at(
        self,
        statuses: list[HistoricalDatasetQualityStatus],
    ) -> str | None:
        values = [
            status.last_validated_at
            for status in statuses
            if status.last_validated_at
        ]
        if not values:
            return None
        return max(values)

    def _quality_findings(
        self,
        report: HistoricalDatasetQualityReport,
    ) -> list[str]:
        findings = self._quality_blocking_errors(report)
        if report.temporal_gaps > 0:
            findings.append(
                f"{report.temporal_gaps} gap(s) temporal(is) detectado(s)"
            )
        return findings

    def _quality_blocking_errors(
        self,
        report: HistoricalDatasetQualityReport,
    ) -> list[str]:
        issues = []
        if report.total_candles <= 0:
            issues.append("total de candles igual a zero")
        if report.duplicate_timestamps > 0:
            issues.append(
                f"{report.duplicate_timestamps} timestamp(s) duplicado(s)"
            )
        if report.invalid_ohlc_candles > 0:
            issues.append(
                f"{report.invalid_ohlc_candles} candle(s) com OHLC invalido"
            )
        if report.invalid_volume_candles > 0:
            issues.append(
                f"{report.invalid_volume_candles} candle(s) com volume invalido"
            )
        return issues

    def start_replay(self) -> ReplayData:
        """Inicia o replay por meio da fachada."""
        return self.replay_service.start()

    def stop_replay(self) -> ReplayData:
        """Para o replay por meio da fachada."""
        return self.replay_service.stop()

    def reset_replay(self) -> ReplayData:
        """Reinicia o replay por meio da fachada."""
        return self.replay_service.reset()

    def next_replay_candle(self) -> ReplayData:
        """Avanca o replay por meio da fachada."""
        return self.replay_service.next_candle()

    def enable_replay_auto_run(self, speed_seconds: float) -> ReplayData:
        """Ativa auto replay por meio da fachada."""
        return self.replay_service.enable_auto_run(speed_seconds)

    def disable_replay_auto_run(self) -> ReplayData:
        """Desativa auto replay por meio da fachada."""
        return self.replay_service.disable_auto_run()

    def is_replay_auto_run_enabled(self) -> bool:
        """Consulta auto replay por meio da fachada."""
        return self.replay_service.is_auto_run_enabled()

    def run_demo_research_experiment(self) -> ResearchExperimentData:
        """Executa experimento demo do Research Lab pela fachada."""
        return self.research_lab_service.run_demo_experiment()

    def run_demo_alpha001_experiment(self) -> ResearchExperimentData:
        """Executa Alpha001Experiment demo pela fachada."""
        return self.research_lab_service.run_demo_alpha001_experiment()

    def list_research_experiments(self) -> list[ResearchExperimentData]:
        """Lista experimentos do Research Lab pela fachada."""
        return self.research_lab_service.list_experiments()

    def last_research_experiment(self) -> ResearchExperimentData | None:
        """Retorna ultimo experimento do Research Lab pela fachada."""
        return self.research_lab_service.last_experiment()

    def clear_research_experiments(self) -> None:
        """Limpa experimentos do Research Lab pela fachada."""
        self.research_lab_service.clear()

    def run_demo_research_benchmarks(self) -> list[BenchmarkData]:
        """Executa benchmarks demo pela fachada."""
        return self.research_lab_service.run_demo_benchmarks()

    def compare_research_benchmarks(self) -> BenchmarkComparisonData:
        """Compara benchmarks do Research Lab pela fachada."""
        return self.research_lab_service.compare_benchmarks()

    def last_benchmark_comparison(self) -> BenchmarkComparisonData | None:
        """Retorna ultima comparacao de benchmarks pela fachada."""
        return self.research_lab_service.last_comparison()

    def list_research_benchmarks(self) -> list[BenchmarkData]:
        """Lista benchmarks do Research Lab pela fachada."""
        return self.research_lab_service.list_benchmarks()

    def list_available_research_strategies(self) -> list[str]:
        """Lista estrategias disponiveis para Research Lab pela fachada."""
        return self.research_lab_service.list_available_strategies()

    def get_alpha001_status(self) -> Alpha001StatusData:
        """Retorna status da Alpha 001 para exibicao no dashboard."""
        return Alpha001StatusData()

    def get_alpha001_paper_status(self) -> Alpha001PaperStatusData:
        """Retorna estado paper Alpha001 pela fachada do dashboard."""
        position = self._paper_position_data(
            self.paper_trading_engine.current_position,
        )
        trades = [
            self._paper_trade_data(trade)
            for trade in self.paper_trading_engine.trades_history
        ]
        equity_curve = list(self.paper_trading_engine.equity_curve)
        return Alpha001PaperStatusData(
            position=position,
            trades_history=trades,
            equity_curve=equity_curve,
            accumulated_result_points=equity_curve[-1],
            total_trades=len(trades),
        )

    def get_alpha001_paper_report(self) -> Alpha001PaperReportData:
        """Retorna relatorio paper Alpha001 pela fachada do dashboard."""
        return self._paper_report_data(
            self.paper_trading_service.generate_report(),
        )

    def process_alpha001_paper_signal(
        self,
        strategy_signal: StrategySignal,
        market_snapshot: MarketSnapshot,
    ) -> Alpha001PaperStatusData:
        """Processa sinal paper Alpha001 sem expor o engine ao dashboard."""
        result = self.paper_trading_engine.process(
            strategy_signal,
            market_snapshot,
        )
        return self._paper_status_from_result(result)

    def get_alpha001_research_report(self) -> Alpha001ResearchReportData:
        """Retorna relatorio de pesquisa da Alpha 001 pela fachada."""
        return self.research_lab_service.alpha001_research_report()

    def run_alpha001_parameter_ranking(
        self,
    ) -> list[Alpha001ParameterRankingData]:
        """Executa ranking Alpha 001 pela fachada."""
        return self.research_lab_service.run_alpha001_parameter_ranking()

    def list_alpha001_parameter_ranking(
        self,
    ) -> list[Alpha001ParameterRankingData]:
        """Lista ranking Alpha 001 pela fachada."""
        return self.research_lab_service.list_alpha001_parameter_ranking()

    def get_alpha001_research_summary(self) -> Alpha001ResearchSummaryData:
        """Retorna resumo estatistico Alpha 001 pela fachada."""
        return self.research_lab_service.get_alpha001_research_summary()

    def get_alpha001_robustness(self) -> Alpha001RobustnessData:
        """Retorna analise de robustez Alpha 001 pela fachada."""
        return self.research_lab_service.get_alpha001_robustness()

    def get_research_report(self) -> ResearchReportData:
        """Retorna relatorio consolidado de experimento pela fachada."""
        return self.research_lab_service.research_report()

    def filter_alpha001_parameter_ranking(
        self,
        validation_status: str,
    ) -> list[Alpha001ParameterRankingData]:
        """Filtra ranking Alpha 001 ja existente por status."""
        ranking = self.list_alpha001_parameter_ranking()
        normalized = validation_status.upper()
        if normalized == "ALL":
            return ranking
        if normalized == "REJECTED":
            return [
                result for result in ranking
                if result.validation_status != "APPROVED"
            ]
        return [
            result for result in ranking
            if result.validation_status == normalized
        ]

    def export_alpha001_results_to_csv(self, output_path: object) -> object:
        """Exporta resultados Alpha 001 para CSV pela fachada."""
        return self.research_lab_service.export_alpha001_results_to_csv(
            output_path,
        )

    def run_demo_parameter_grid(self) -> list[ParameterGridData]:
        """Executa grade demo de parametros pela fachada."""
        return self.research_lab_service.run_demo_parameter_grid()

    def list_parameter_grid_results(self) -> list[ParameterGridData]:
        """Lista resultados da grade pela fachada."""
        return self.research_lab_service.list_parameter_grid_results()

    def best_parameter_grid_result(self) -> ParameterGridData | None:
        """Retorna melhor combinacao da grade pela fachada."""
        return self.research_lab_service.best_parameter_grid_result()

    def validate_research_benchmarks(self) -> list[ExperimentValidationData]:
        """Valida benchmarks do Research Lab pela fachada."""
        return self.research_lab_service.validate_all_benchmarks()

    def list_benchmark_validations(self) -> list[ExperimentValidationData]:
        """Lista validacoes estatisticas pela fachada."""
        return self.research_lab_service.list_validations()

    def last_benchmark_validation(self) -> ExperimentValidationData | None:
        """Retorna ultima validacao estatistica pela fachada."""
        return self.research_lab_service.last_validation()

    def _to_regime(self, snapshot: MarketSnapshot | None) -> RegimeData | None:
        if snapshot is None:
            return None
        return self.regime_service.analyze(snapshot)

    def _load_selected_historical_dataset(self) -> HistoricalDataset:
        metadata = self.get_selected_historical_dataset()
        if metadata is None:
            raise ValueError("Nenhum dataset historico selecionado.")
        source = self._selected_historical_dataset_source(metadata)
        return self.historical_data_provider.load(
            source,
            symbol=metadata.ativo,
            timeframe=metadata.timeframe,
        )

    def _selected_historical_dataset_source(
        self,
        metadata: HistoricalDatasetMetadata,
    ) -> object:
        source = self.historical_dataset_catalog.get_dataset_source(
            metadata.dataset_id
        )
        if source is not None:
            return source
        provider_source = self._provider_dataset_source(metadata.dataset_id)
        if provider_source is not None:
            return provider_source
        return metadata.dataset_id

    def _provider_dataset_source(self, dataset_id: str) -> str | None:
        for record in self._provider_dataset_records():
            metadata = self._provider_metadata(record)
            if self._dataset_id(metadata, record) != dataset_id:
                continue
            file_name = metadata.get("file_path") or metadata.get("data_file")
            if isinstance(file_name, str) and file_name.strip():
                return f"{getattr(record, 'path', '')}/{file_name}"
        return None

    def _readiness_from_provider_metadata(
        self,
        dataset_id: str,
    ) -> HistoricalDatasetReadiness | None:
        for record in self._provider_dataset_records():
            metadata = self._provider_metadata(record)
            if self._dataset_id(metadata, record) != dataset_id:
                continue
            status = self._dataset_status(metadata).upper()
            if status.startswith("CERTIFIED"):
                return HistoricalDatasetReadiness(
                    dataset_id=dataset_id,
                    readiness="READY_FOR_REPLAY_AND_RESEARCH",
                    reasons=[],
                )
            readiness = self._metadata_text(metadata, "readiness_status").upper()
            if readiness.startswith("VALIDATED"):
                return HistoricalDatasetReadiness(
                    dataset_id=dataset_id,
                    readiness="READY_FOR_REPLAY_AND_RESEARCH",
                    reasons=[],
                )
            return None
        return None

    def _historical_dataset_load_error(self) -> str:
        errors = getattr(self.historical_data_provider, "errors", [])
        if errors:
            return "; ".join(errors)
        return "Dataset historico selecionado sem candles."

    def _invalid_ohlc_candles(self, candles: list[object]) -> int:
        return len([candle for candle in candles if not self._ohlc_is_valid(candle)])

    def _ohlc_is_valid(self, candle: object) -> bool:
        abertura = getattr(candle, "abertura", None)
        maxima = getattr(candle, "maxima", None)
        minima = getattr(candle, "minima", None)
        fechamento = getattr(candle, "fechamento", None)
        if None in {abertura, maxima, minima, fechamento}:
            return False
        return (
            maxima >= minima
            and maxima >= abertura
            and maxima >= fechamento
            and minima <= abertura
            and minima <= fechamento
        )

    def _invalid_volume_candles(self, candles: list[object]) -> int:
        return len(
            [
                candle
                for candle in candles
                if not self._volume_is_valid(getattr(candle, "volume", None))
            ]
        )

    def _volume_is_valid(self, volume: object | None) -> bool:
        if volume is None:
            return False
        try:
            return float(volume) >= 0
        except (TypeError, ValueError):
            return False

    def _duplicate_timestamps(self, candles: list[object]) -> int:
        timestamps = [getattr(candle, "data", None) for candle in candles]
        seen = set()
        duplicates = 0
        for timestamp in timestamps:
            if timestamp in seen:
                duplicates += 1
            seen.add(timestamp)
        return duplicates

    def _temporal_gaps(self, candles: list[object], timeframe: str) -> int:
        expected_minutes = self._timeframe_minutes(timeframe)
        if expected_minutes is None:
            return 0
        datetimes = [
            self._parse_candle_datetime(getattr(candle, "data", ""))
            for candle in candles
        ]
        valid_datetimes = [value for value in datetimes if value is not None]
        gaps = 0
        for previous, current in zip(valid_datetimes, valid_datetimes[1:]):
            delta_minutes = (current - previous).total_seconds() / 60
            if delta_minutes > expected_minutes:
                gaps += 1
        return gaps

    def _timeframe_minutes(self, timeframe: str) -> int | None:
        normalized = timeframe.strip().lower()
        if not normalized.endswith("m"):
            return None
        try:
            return int(normalized[:-1])
        except ValueError:
            return None

    def _parse_candle_datetime(self, value: str) -> datetime | None:
        for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%d %H:%M:%S", "%d/%m/%Y %H:%M"):
            try:
                return datetime.strptime(value, fmt)
            except (TypeError, ValueError):
                continue
        return None

    def _is_uploaded_csv(self, value: object) -> bool:
        return hasattr(value, "getvalue") or hasattr(value, "read")

    def _load_uploaded_replay_csv(self, uploaded_file: object) -> ReplayData:
        temp_path = self._write_uploaded_csv(uploaded_file)
        try:
            return self.replay_service.load_historical_csv(temp_path)
        finally:
            temp_path.unlink(missing_ok=True)

    def _write_uploaded_csv(self, uploaded_file: object) -> Path:
        suffix = self._uploaded_suffix(uploaded_file)
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as handle:
            handle.write(self._uploaded_bytes(uploaded_file))
            return Path(handle.name)

    def _uploaded_suffix(self, uploaded_file: object) -> str:
        name = str(getattr(uploaded_file, "name", "historical.csv"))
        suffix = Path(name).suffix
        if suffix.lower() == ".csv":
            return suffix
        return ".csv"

    def _uploaded_bytes(self, uploaded_file: object) -> bytes:
        if hasattr(uploaded_file, "getvalue"):
            content = uploaded_file.getvalue()
        else:
            content = uploaded_file.read()
        if isinstance(content, str):
            return content.encode("utf-8")
        return bytes(content)

    def _paper_status_from_result(
        self,
        result: PaperTradingResult,
    ) -> Alpha001PaperStatusData:
        trades = [self._paper_trade_data(trade) for trade in result.trades_history]
        return Alpha001PaperStatusData(
            position=self._paper_position_data(result.position),
            trades_history=trades,
            equity_curve=list(result.equity_curve),
            accumulated_result_points=result.equity_curve[-1],
            total_trades=len(trades),
        )

    def _paper_report_data(
        self,
        report: PaperTradingReport,
    ) -> Alpha001PaperReportData:
        return Alpha001PaperReportData(
            status=report.status,
            total_operations=report.total_operations,
            paper_win_rate=float(report.paper_win_rate),
            accumulated_result_points=float(report.accumulated_result_points),
            max_drawdown_points=float(report.max_drawdown_points),
            max_loss_sequence=report.max_loss_sequence,
            current_position=self._paper_position_data(
                report.current_position,
            ),
        )

    def _paper_position_data(
        self,
        position: object | None,
    ) -> Alpha001PaperPositionData | None:
        if position is None:
            return None
        return Alpha001PaperPositionData(
            side=position.side,
            quantity=position.quantity,
            entry_price=float(position.entry_price),
            stop=float(position.stop),
            target=float(position.target),
            status=getattr(position, "status", "OPEN"),
            exit_price=getattr(position, "exit_price", None),
            result_points=float(getattr(position, "result_points", 0.0)),
            close_reason=getattr(position, "close_reason", None),
        )

    def _paper_trade_data(self, trade: object) -> Alpha001PaperTradeData:
        return Alpha001PaperTradeData(
            side=trade.side,
            quantity=trade.quantity,
            entry_price=float(trade.entry_price),
            exit_price=float(trade.exit_price),
            result_points=float(trade.result_points),
            close_reason=trade.close_reason,
        )

    def _to_research(
        self,
        snapshot: MarketSnapshot | None,
    ) -> ResearchData | None:
        if snapshot is None and not self._has_research_inputs():
            return None
        return self.research_service.analyze(
            self._research_feature_snapshot(snapshot),
            self._research_regime_analysis(snapshot),
            self._research_market_memory(),
        )

    def _has_research_inputs(self) -> bool:
        return (
            self.feature_snapshot is not None
            and self.regime_analysis is not None
            and self.market_memory is not None
        )

    def _research_feature_snapshot(
        self,
        snapshot: MarketSnapshot | None,
    ) -> FeatureSnapshot:
        if self.feature_snapshot is not None:
            return self.feature_snapshot
        return FeatureSnapshot(
            momentum=self._demo_momentum(snapshot),
            average_range=self._demo_average_range(snapshot),
            highest_high=None,
            lowest_low=None,
            direction=self._demo_direction(snapshot),
            candles_count=20,
            trend_strength=self._demo_trend_strength(snapshot),
            volatility_level=self._demo_volatility_level(snapshot),
        )

    def _research_regime_analysis(
        self,
        snapshot: MarketSnapshot | None,
    ) -> RegimeAnalysis:
        if self.regime_analysis is not None:
            return self.regime_analysis
        return RegimeAnalysis(
            regime=self._demo_regime(snapshot),
            confidence=0.70,
            description="Pesquisa quantitativa demonstrativa.",
        )

    def _research_market_memory(self) -> MarketMemory:
        if self.market_memory is not None:
            return self.market_memory
        return build_demo_market_memory()

    def _demo_direction(self, snapshot: MarketSnapshot | None) -> str:
        if snapshot and snapshot.regime.upper() == "BAIXA":
            return "DOWN"
        if snapshot and snapshot.regime.upper() == "ALTA":
            return "UP"
        return "SIDEWAYS"

    def _demo_momentum(self, snapshot: MarketSnapshot | None) -> float:
        direction = self._demo_direction(snapshot)
        if direction == "UP":
            return 10.0
        if direction == "DOWN":
            return -10.0
        return 0.0

    def _demo_average_range(self, snapshot: MarketSnapshot | None) -> float:
        if snapshot is None:
            return 10.0
        return snapshot.volatility

    def _demo_trend_strength(self, snapshot: MarketSnapshot | None) -> float:
        if snapshot is None:
            return 0.90
        return snapshot.trend_strength

    def _demo_volatility_level(self, snapshot: MarketSnapshot | None) -> str:
        if snapshot is None:
            return "MEDIUM"
        if snapshot.volatility < 10:
            return "LOW"
        if snapshot.volatility < 30:
            return "MEDIUM"
        return "HIGH"

    def _demo_regime(self, snapshot: MarketSnapshot | None) -> MarketRegime:
        if snapshot is None:
            return MarketRegime.TREND
        if snapshot.trend_strength >= 0.70:
            return MarketRegime.TREND
        if snapshot.volatility >= 80:
            return MarketRegime.HIGH_VOLATILITY
        if snapshot.volatility <= 15:
            return MarketRegime.LOW_VOLATILITY
        if snapshot.regime.upper() == "RANGE":
            return MarketRegime.RANGE
        return MarketRegime.UNKNOWN

    def _to_signal(
        self,
        snapshot: MarketSnapshot | None,
    ) -> StrategySignal | None:
        if snapshot is None:
            return None

        score = int(snapshot.market_dna_score)
        return StrategySignal(
            decision="WAIT",
            score=score,
            confidence=0.0,
            reasons=["Dashboard snapshot"],
        )
