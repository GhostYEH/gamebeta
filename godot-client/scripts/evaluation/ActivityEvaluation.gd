class_name ActivityEvaluation
extends RefCounted
## ActivityEvaluation — 场景活动统一判定入口（评估层总装）。
## 分发到 choice / construct.placement / 既有 ActivityRegistry 判定器；
## 把所有结果规整到统一合同，补诊断/补救、重复识别、证据评分与提示阶梯入口。
## 本层不写存档、不碰 UI；课程文案只来自活动数据。

static func evaluate(activity: Dictionary, payload: Variant, ctx: Dictionary = {}) -> Dictionary:
    if typeof(activity) != TYPE_DICTIONARY:
        return EvaluationContract.malformed("", "活动配置缺失，无法判定。")

    var interaction: Dictionary = activity.get("interaction", {})
    var params: Dictionary = interaction.get("params", {})
    var validator := str(interaction.get("validator", interaction.get("type", "")))
    var activity_id := str(activity.get("activityId", ""))
    var raw: Dictionary

    match validator:
        "construct.placement":
            raw = ConstructPlacementValidator.validate(params, payload, activity)
        "choice", "choice.check":
            var check_payload := {"optionId": payload.get("choiceId", payload.get("optionId", payload.get("option_id", "")))}
            raw = CheckEvaluator.evaluate({}, activity, check_payload, ctx)
        _:
            raw = _delegate_registry(activity, payload, validator)

    raw = EvaluationContract.normalize(raw, validator)

    # 既有 Registry 路径的重复识别（choice / construct 已在各自判定器内处理）。
    if validator not in ["choice", "choice.check", "construct.placement"]:
        var sig := AnswerTracker.signature(activity_id, payload)
        if bool(raw.get("ok", false)):
            AnswerTracker.record_success(activity_id)
        elif AnswerTracker.is_repeated(activity_id, sig):
            raw["code"] = "repeated"
            raw["evidence"]["repeated"] = true
        else:
            AnswerTracker.record_failure(activity_id, sig)

    _apply_lifecycle(raw, ctx)
    _fill_diagnosis_from_modes(activity, raw)

    raw["rubric"] = EvidenceRubric.score(activity, raw, ctx)
    raw["validator"] = validator
    raw["activityId"] = activity_id
    raw["hintsAvailable"] = HintLadder.authored_hint_count(activity)
    return raw

## 提示阶梯：与现有调用兼容 {level, total, text, exhausted}，额外带 source。
static func hint_for(activity: Dictionary, level: int, ctx: Dictionary = {}) -> Dictionary:
    if typeof(activity) != TYPE_DICTIONARY:
        return {"level": 0, "total": 0, "text": "活动配置缺失。", "exhausted": true, "source": "none"}
    return HintLadder.for_activity(activity, level, ctx)

## 按失败码取补救提示（兼容旧调用）。
static func failure_hint(activity: Dictionary, code: String) -> Dictionary:
    var modes := EvaluationContract.failure_modes_of(activity)
    var mode := EvaluationContract.failure_mode(modes, code)
    if mode.is_empty():
        return {}
    return {
        "level": 0,
        "total": 0,
        "text": str(mode.get("remedy", "")),
        "diagnosis": str(mode.get("diagnosis", "")),
        "exhausted": true
    }

static var _registry: RefCounted

static func _registry_instance() -> RefCounted:
    if _registry != null:
        return _registry
    var script: GDScript = load("res://scripts/quest/ActivityRegistry.gd") as GDScript
    if script == null:
        return null
    var inst: Variant = script.new()
    if inst is RefCounted:
        _registry = inst
    return _registry

static func _delegate_registry(activity: Dictionary, payload: Variant, validator: String) -> Dictionary:
    # 动态加载 Main 所有的 ActivityRegistry，避免评估层对其编译期静态依赖；
    # 注册表脚本不可用（headless/裁剪上下文）时按降级处理，绝不静默通过。
    var inst := _registry_instance()
    if inst == null or not inst.has_method("validate"):
        return {
            "ok": false,
            "degraded": true,
            "feedback": "该活动类型尚未接入运行时判定；已降级记录，可由显式确认完成。",
            "evidence": {"validator": validator, "degraded": true}
        }
    var raw: Variant = inst.call("validate", activity, payload)
    if typeof(raw) != TYPE_DICTIONARY:
        return {
            "ok": false,
            "degraded": true,
            "feedback": "该活动类型尚未接入运行时判定；判定器返回了无效结果，已降级记录。",
            "evidence": {"validator": validator, "degraded": true}
        }
    # Registry 旧结构没有 code：按结果与证据推断保守 code。
    if not raw.has("code") or str(raw.get("code", "")) == "":
        if bool(raw.get("degraded", false)):
            raw["code"] = "degraded"
        elif bool(raw.get("ok", false)):
            raw["code"] = "correct"
        elif raw.get("evidence", {}).has("missing"):
            raw["code"] = "incomplete"
        else:
            raw["code"] = "rejected"
    return raw

## 生命周期码：abandoned / timeout 由调用方通过 ctx 标记（当前 Director 尚未传入，预留）。
static func _apply_lifecycle(raw: Dictionary, ctx: Dictionary) -> void:
    if bool(ctx.get("abandoned", false)):
        raw["code"] = "abandoned"
        return
    var timeout_sec := int(ctx.get("timeoutSec", 0))
    if timeout_sec > 0:
        var duration := int(ctx.get("durationSec", 0))
        if duration >= timeout_sec:
            raw["code"] = "timeout"

static func _fill_diagnosis_from_modes(activity: Dictionary, raw: Dictionary) -> void:
    var modes := EvaluationContract.failure_modes_of(activity)
    if modes.is_empty():
        return
    var mode := EvaluationContract.failure_mode(modes, str(raw.get("code", "")))
    if mode.is_empty():
        return
    if str(raw.get("diagnosis", "")) == "":
        raw["diagnosis"] = str(mode.get("diagnosis", ""))
    if str(raw.get("remedy", "")) == "":
        raw["remedy"] = str(mode.get("remedy", ""))
