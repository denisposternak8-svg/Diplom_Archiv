"""Report data availability without inventing feasibility scores."""
from core import CRITERIA, WEIGHTS, evaluate

REASONS = {
    'K1': 'Нужен подтверждённый поиск по массиву и согласованный знаменатель нормирования. Один фрагмент не определяет патентную активность.',
    'K2': 'Нужен временной ряд подтверждённых применений по годам и согласованный период.',
    'K3': 'Нужны классы МПК подтверждённых применений и выбранный набор групп для сравнения.',
    'K4': 'Нужно подтвердить связь с IDFE и уровень свидетельства: описание конструкции, изготовление, испытания или эксплуатация. Шкала пока предложена для обсуждения.',
    'K5': 'Нужны диапазоны физических величин, единицы и требования выбранного класса устройств.',
    'K6': 'Нужны проверенные научные публикации и согласованная шкала научной обоснованности.',
    'K7': 'Нужны требования к изготовлению, настройке и обслуживанию, а также согласованная шкала сложности.',
    'K8': 'Нужны сведения о материалах и компонентах, условиях снабжения и шкала доступности.'
}

def automatic_assessment(result, findings):
    match = result.get('matching_value') or {}
    effect_id = match.get('IDFE')
    evaluation = evaluate(effect_id or '', findings, {})
    blocked = result.get('validation') != 'needs_review'
    for item in evaluation['criteria']:
        item['basis'] = REASONS[item['code']]
        item['status'] = 'needs_data'
        if blocked:
            item['basis'] = 'Извлечение не подтверждено. ' + item['basis']
    evaluation.update(
        IDFE=effect_id,
        mode='data_availability',
        status='needs_confirmation' if effect_id else 'effect_unresolved',
        explanation='Числовые баллы появятся после получения достаточных данных и настройки правил расчёта. Ручная оценка доступна в отдельном разделе.'
    )
    return evaluation
