import collections
from app import db
from app.models import User, AudioFile, PDFFile, Chat, ChatMessage
from sqlalchemy import func, Date, cast
from datetime import datetime, timedelta

def _extract_text_from_json(json_data):
    """Recursively extracts all string values from a JSON object."""
    texts = []
    if isinstance(json_data, dict):
        for key, value in json_data.items():
            texts.extend(_extract_text_from_json(value))
    elif isinstance(json_data, list):
        for item in json_data:
            texts.extend(_extract_text_from_json(item))
    elif isinstance(json_data, str):
        texts.append(json_data)
    return texts

def _count_words(text_content):
    """Counts words in a given text or list of texts."""
    if not text_content:
        return 0
    if isinstance(text_content, list):
        text_content = " ".join(text_content)
    return len(text_content.split())

def _count_characters(text_content):
    """Counts characters in a given text or list of texts."""
    if not text_content:
        return 0
    if isinstance(text_content, list):
        text_content = "".join(text_content)
    return len(text_content)

def _format_size_kb(size_kb):
    """Formats size in KB to a human-readable string (KB, MB, GB)."""
    if size_kb is None:
        return "0 KB"
    if size_kb < 1024:
        return f"{size_kb:.2f} KB"
    elif size_kb < 1024 * 1024:
        return f"{size_kb / 1024:.2f} MB"
    else:
        return f"{size_kb / (1024 * 1024):.2f} GB"

# 1. Kullanıcının toplam yüklediği ses kayıtlarının süresi.
def get_total_audio_duration(user_id):
    total_duration_sec = db.session.query(func.sum(AudioFile.duration_sec)).filter(
        AudioFile.user_id == user_id,
        AudioFile.is_deleted == False
    ).scalar()
    return round(total_duration_sec or 0, 2)

# 2. Kullanıcının toplam yüklediği ses kaydı sayısı.
def get_total_audio_count(user_id):
    return AudioFile.query.filter(
        AudioFile.user_id == user_id,
        AudioFile.is_deleted == False
    ).count()

# 3. Kullanıcının toplam yüklediği ses kayıtlarından çıkan transcript kelime sayısı.
def get_total_audio_transcription_word_count(user_id):
    audios = AudioFile.query.filter(
        AudioFile.user_id == user_id,
        AudioFile.is_deleted == False,
        AudioFile.transcription_text.isnot(None)
    ).all()
    total_words = 0
    for audio in audios:
        total_words += _count_words(audio.transcription_text)
    return total_words

# 4. Kullanıcının toplam yüklediği ses kayıtlarından çıkan transcript harf sayısı.
def get_total_audio_transcription_char_count(user_id):
    audios = AudioFile.query.filter(
        AudioFile.user_id == user_id,
        AudioFile.is_deleted == False,
        AudioFile.transcription_text.isnot(None)
    ).all()
    total_chars = 0
    for audio in audios:
        total_chars += _count_characters(audio.transcription_text)
    return total_chars

# 5. Kullanıcının toplam yüklediği ses kayıtlarının özet türleri ve özet sayıları.
def get_audio_summary_type_counts(user_id):
    counts = db.session.query(AudioFile.summary_type, func.count(AudioFile.id)).filter(
        AudioFile.user_id == user_id,
        AudioFile.is_deleted == False,
        AudioFile.summary_type.isnot(None)
    ).group_by(AudioFile.summary_type).all()
    return {type_name: count for type_name, count in counts}

# 6. Kullanıcının toplam yüklediği ses kayıtlarının boyutu (gb, mgb, kb vs).
def get_total_audio_size(user_id):
    total_size_kb = db.session.query(func.sum(AudioFile.file_size_kb)).filter(
        AudioFile.user_id == user_id,
        AudioFile.is_deleted == False
    ).scalar()
    return _format_size_kb(total_size_kb or 0)

# 7. Kullanıcının ses kaydı yükleme grafiği günlük kaç tane yüklemiş vs.
def get_daily_audio_upload_counts(user_id, days_limit=30):
    # Counts for the last 'days_limit' days
    start_date = datetime.utcnow().date() - timedelta(days=days_limit -1)
    daily_counts_query = db.session.query(
        cast(AudioFile.created_at, Date).label('upload_date'),
        func.count(AudioFile.id).label('count')
    ).filter(
        AudioFile.user_id == user_id,
        AudioFile.is_deleted == False,
        cast(AudioFile.created_at, Date) >= start_date
    ).group_by('upload_date').order_by('upload_date').all()

    # Prepare a dictionary with all dates in the range initialized to 0
    counts_dict = { (start_date + timedelta(days=i)).strftime("%Y-%m-%d"): 0 for i in range(days_limit) }
    for row in daily_counts_query:
        counts_dict[row.upload_date.strftime("%Y-%m-%d")] = row.count
    return counts_dict


# 8. Kullanıcının toplam yüklediği ses kayıtlarının özetlerinin toplam kelime sayısı.
def get_total_audio_summary_word_count(user_id):
    audios = AudioFile.query.filter(
        AudioFile.user_id == user_id,
        AudioFile.is_deleted == False,
        AudioFile.summary_text.isnot(None)
    ).all()
    total_words = 0
    for audio in audios:
        if audio.summary_text:
            extracted_texts = _extract_text_from_json(audio.summary_text)
            total_words += _count_words(extracted_texts)
    return total_words

# 9. Kullanıcının toplam yüklediği ses kayıtlarının özetlerinin toplam harf sayısı.
def get_total_audio_summary_char_count(user_id):
    audios = AudioFile.query.filter(
        AudioFile.user_id == user_id,
        AudioFile.is_deleted == False,
        AudioFile.summary_text.isnot(None)
    ).all()
    total_chars = 0
    for audio in audios:
        if audio.summary_text:
            extracted_texts = _extract_text_from_json(audio.summary_text)
            total_chars += _count_characters(extracted_texts)
    return total_chars

# 10. Kullanıcının toplam attığı mesaj sayısı.
def get_total_user_messages_count(user_id):
    return ChatMessage.query.join(Chat).filter(
        Chat.user_id == user_id,
        ChatMessage.sender == 'user'
    ).count()

# 11. Kullanıcının toplam oluşturduğu chat sayısı.
def get_total_user_chats_count(user_id):
    return Chat.query.filter(Chat.user_id == user_id).count()

# 12. Kullanıcının toplam oluşturduğu chatlerin kategorik dağılımı.
def get_chat_category_distribution(user_id):
    chats = Chat.query.filter(Chat.user_id == user_id).all()
    distribution = collections.defaultdict(int)
    for chat in chats:
        if chat.audio_file_id:
            distribution['Audio Chat'] += 1
        elif chat.pdf_file_id:
            distribution['PDF Chat'] += 1
        else:
            distribution['Other Chat'] +=1 # Should not happen with current constraints
    return dict(distribution)

# 13. Kullanıcının toplam yüklediği pdflerin toplam sayısı.
def get_total_pdf_count(user_id):
    return PDFFile.query.filter(
        PDFFile.user_id == user_id,
        PDFFile.is_deleted == False
    ).count()

# 14. Kullanıcının toplam yüklediği pdflerin toplam sayfa sayısı.
def get_total_pdf_page_count(user_id):
    total_pages = db.session.query(func.sum(PDFFile.page_count)).filter(
        PDFFile.user_id == user_id,
        PDFFile.is_deleted == False,
        PDFFile.page_count.isnot(None)
    ).scalar()
    return total_pages or 0

# 15. Kullanıcının toplam yüklediği pdflerin toplam kelime sayısı.
def get_total_pdf_extracted_text_word_count(user_id):
    pdfs = PDFFile.query.filter(
        PDFFile.user_id == user_id,
        PDFFile.is_deleted == False,
        PDFFile.extracted_text.isnot(None)
    ).all()
    total_words = 0
    for pdf in pdfs:
        total_words += _count_words(pdf.extracted_text)
    return total_words

# 16. Kullanıcının toplam yüklediği pdflerin toplam harf sayısı.
def get_total_pdf_extracted_text_char_count(user_id):
    pdfs = PDFFile.query.filter(
        PDFFile.user_id == user_id,
        PDFFile.is_deleted == False,
        PDFFile.extracted_text.isnot(None)
    ).all()
    total_chars = 0
    for pdf in pdfs:
        total_chars += _count_characters(pdf.extracted_text)
    return total_chars

# 17. Kullanıcının toplam yüklediği pdflerin toplam boyutu.
def get_total_pdf_size(user_id):
    total_size_kb = db.session.query(func.sum(PDFFile.file_size_kb)).filter(
        PDFFile.user_id == user_id,
        PDFFile.is_deleted == False,
        PDFFile.file_size_kb.isnot(None)
    ).scalar()
    return _format_size_kb(total_size_kb or 0)

# 18. Özet Türlerine Göre Kelime/Harf Dağılımı (Ses Kayıtları)
def get_word_char_count_by_audio_summary_type(user_id):
    audios = AudioFile.query.filter(
        AudioFile.user_id == user_id,
        AudioFile.is_deleted == False,
        AudioFile.summary_text.isnot(None),
        AudioFile.summary_type.isnot(None)
    ).all()

    stats_by_type = collections.defaultdict(lambda: {'words': 0, 'chars': 0})

    for audio in audios:
        if audio.summary_text and audio.summary_type:
            extracted_texts = _extract_text_from_json(audio.summary_text)
            stats_by_type[audio.summary_type]['words'] += _count_words(extracted_texts)
            stats_by_type[audio.summary_type]['chars'] += _count_characters(extracted_texts)
    
    return dict(stats_by_type)

# 19. Özet Türüne Göre Ses Kayıt Süreleri Dağılımı
def get_audio_duration_by_summary_type(user_id):
    duration_stats = db.session.query(
        AudioFile.summary_type,
        func.sum(AudioFile.duration_sec).label('total_duration')
    ).filter(
        AudioFile.user_id == user_id,
        AudioFile.is_deleted == False,
        AudioFile.summary_type.isnot(None)
    ).group_by(AudioFile.summary_type).all()

    return {summary_type: round(total_duration or 0, 2) for summary_type, total_duration in duration_stats}


def get_all_user_statistics(user_id):
    """Gathers all statistics for a given user."""
    stats = {
        "total_audio_duration": get_total_audio_duration(user_id),
        "total_audio_count": get_total_audio_count(user_id),
        "total_audio_transcription_word_count": get_total_audio_transcription_word_count(user_id),
        "total_audio_transcription_char_count": get_total_audio_transcription_char_count(user_id),
        "audio_summary_type_counts": get_audio_summary_type_counts(user_id),
        "total_audio_size": get_total_audio_size(user_id),
        "daily_audio_upload_counts": get_daily_audio_upload_counts(user_id),
        "total_audio_summary_word_count": get_total_audio_summary_word_count(user_id),
        "total_audio_summary_char_count": get_total_audio_summary_char_count(user_id),
        "total_user_messages_count": get_total_user_messages_count(user_id),
        "total_user_chats_count": get_total_user_chats_count(user_id),
        "chat_category_distribution": get_chat_category_distribution(user_id),
        "total_pdf_count": get_total_pdf_count(user_id),
        "total_pdf_page_count": get_total_pdf_page_count(user_id),
        "total_pdf_extracted_text_word_count": get_total_pdf_extracted_text_word_count(user_id),
        "total_pdf_extracted_text_char_count": get_total_pdf_extracted_text_char_count(user_id),
        "total_pdf_size": get_total_pdf_size(user_id),
        "word_char_count_by_audio_summary_type": get_word_char_count_by_audio_summary_type(user_id),
        "audio_duration_by_summary_type": get_audio_duration_by_summary_type(user_id),
    }
    return stats
