"""What the person should gather before talking to the lawyer. A starting list, not a legal rule."""

from legal_intake_chatbot.domain.intake_case import ClaimCategory

DOCUMENTS_FOR_CATEGORY = {
    ClaimCategory.UNDUE_CREDIT_LISTING: (
        "Consulta do Serasa ou SPC que mostra a dívida",
        "Comprovante de pagamento, se a conta já foi paga",
    ),
    ClaimCategory.IMPROPER_CHARGE: (
        "Faturas ou extratos com a cobrança",
        "Contrato ou tela da contratação, se houver",
        "Protocolos de atendimento",
    ),
    ClaimCategory.BANK_ABUSE: (
        "Extratos com as tarifas ou os descontos",
        "Contrato da conta ou do empréstimo",
    ),
    ClaimCategory.ABUSIVE_COLLECTION: (
        "Histórico de ligações e prints das mensagens",
        "Nome de quem presenciou a cobrança, se houver",
    ),
    ClaimCategory.DEFECTIVE_PRODUCT: (
        "Nota fiscal",
        "Fotos ou vídeos do defeito",
        "Conversas e protocolos com a loja ou a assistência técnica",
    ),
    ClaimCategory.UNDELIVERED_ORDER: (
        "Comprovante da compra com o prazo de entrega",
        "Conversas com a loja",
    ),
    ClaimCategory.FLIGHT_PROBLEM: (
        "Passagem ou cartão de embarque",
        "Aviso de atraso ou cancelamento, ou o registro da bagagem",
        "Recibos dos gastos causados pelo problema",
    ),
    ClaimCategory.UNPAID_SEVERANCE: (
        "Carteira de trabalho",
        "Termo de rescisão",
        "Extrato do FGTS",
    ),
    ClaimCategory.UNPAID_WAGES: (
        "Carteira de trabalho",
        "Holerites",
        "Registros de ponto ou mensagens que mostrem o horário",
    ),
    ClaimCategory.UNREGISTERED_WORK: (
        "Comprovantes dos pagamentos recebidos",
        "Mensagens com ordens ou horários de trabalho",
        "Contrato ou notas fiscais, se trabalhou como PJ",
    ),
    ClaimCategory.UNSAFE_WORK: (
        "Carteira de trabalho",
        "Atestados e laudos médicos",
        "Fotos do local de trabalho e a CAT, se houver",
    ),
    ClaimCategory.WORKPLACE_HARASSMENT: (
        "Mensagens, e-mails ou áudios",
        "Nome de quem presenciou, se houver",
    ),
    ClaimCategory.OTHER: ("Contratos, recibos e conversas sobre o problema",),
}


def documents_for(category: ClaimCategory) -> tuple[str, ...]:
    return DOCUMENTS_FOR_CATEGORY[category]
