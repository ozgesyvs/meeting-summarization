import os
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, login_user, logout_user, current_user
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename
from app.models import User, AudioFile, PDFFile, UserActivity, Chat, ChatMessage, now_istanbul_naive # Added PDFFile and now_istanbul_naive
from app.utils import save_file_with_uuid
from app import db
from app.forms import RegistrationForm, LoginForm, EditProfileForm, ChangePasswordForm, AudioUploadForm, DeleteAccountForm, PDFUploadForm
from app.ai import transcribe_file, process_text, get_ai_response, generate_subject_from_transcription, extract_text_from_pdf
from app.statistics_calculator import get_all_user_statistics # Added for statistics
from flask import current_app
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError # Added for handling race conditions
main = Blueprint('main', __name__)
from pydub import AudioSegment
@main.route('/upload_audio', methods=['GET', 'POST'])
@login_required
def upload_audio():
    form = AudioUploadForm()
    if form.validate_on_submit():
        processing_start_time = now_istanbul_naive() # CAPTURE START TIME

        audio_storage = form.audio.data
        prompt_criteria = form.prompt.data
        
        # Ensure upload folder exists
        upload_folder = os.path.join(current_app.root_path, 'static', 'uploads', 'audio')
        os.makedirs(upload_folder, exist_ok=True)

        # 1) Save file to disk with UUID name
        new_filename = save_file_with_uuid(audio_storage, upload_folder)
        full_path = os.path.join(upload_folder, new_filename)
        file_relative_path = os.path.join('uploads', 'audio', new_filename).replace('\\', '/')

        # 2) Calculate file size (KB) and duration (sec)
        size_bytes = os.path.getsize(full_path)
        size_kb = round(size_bytes / 1024.0, 2)
        audio_segment = AudioSegment.from_file(full_path)
        duration_sec = round(len(audio_segment) / 1000.0, 2)

        # 3) Check if the same user already uploaded this audio
        existing = AudioFile.query.filter_by(
            user_id=current_user.id,
            file_size_kb=size_kb,
            duration_sec=duration_sec,
            is_deleted=False
        ).first()
        if existing:
            flash('Bu ses kaydı daha önce yüklendi. Mevcut sonuçları gösteriyorum.', 'info')
            return render_template('result.html',
                                   transcription=existing.transcription_text,
                                   summary=existing.summary_text)

        # 4) Transcribe and summarize
        audio_storage.stream.seek(0)
        transcription = transcribe_file(audio_storage)
        if transcription is None:
            flash('Döküm oluşturma başarısız oldu.', 'danger')
            return redirect(url_for('main.upload_audio'))

        summary = process_text(transcription, criteria=prompt_criteria)
        
        summary_completed_time = now_istanbul_naive() # CAPTURE END TIME

        prompt_type_map = {
            'comprehensive_analysis': 'Kapsamlı Analiz',
            'meeting_summary': 'Toplantı Özeti',
            'education_summary': 'Eğitim Özeti',
            'interview_summary': 'Röportaj/Mülakat Özeti'
        }
        prompt_type = prompt_type_map.get(prompt_criteria, 'Unknown')

        # 5) Save new AudioFile record
        new_audio = AudioFile(
            uuid_filename=new_filename,
            orjinal_filename=audio_storage.filename,
            file_path=file_relative_path,
            transcription_text=transcription,
            summary_type=prompt_type,
            summary_text=summary,
            file_size_kb=size_kb,
            duration_sec=duration_sec, # This is the audio's own duration
            user_id=current_user.id,
            upload_timestamp=processing_start_time # EXPLICITLY SET upload_timestamp
        )
        new_audio.summary_completed_timestamp = summary_completed_time
        new_audio.processing_duration_seconds = (new_audio.summary_completed_timestamp - new_audio.upload_timestamp).total_seconds()

        db.session.add(new_audio)
        db.session.add(UserActivity(
            user_id=current_user.id,
            activity='Ses dosyası yüklendi',
            timestamp=now_istanbul_naive() # Use Istanbul time
        ))
        db.session.commit() # Commit AudioFile and UserActivity

        # Automatically create a chat for the new audio file
        try:
            # Check if a chat already exists for this audio file (e.g., race condition or re-upload)
            existing_chat = Chat.query.filter_by(user_id=current_user.id, audio_file_id=new_audio.id).first()
            if not existing_chat:
                chat_subject = generate_subject_from_transcription(transcription)
                if not chat_subject: # Fallback subject if generation fails
                    chat_subject = f"Sohbet: {new_audio.orjinal_filename[:50]}"
                
                new_chat = Chat(
                    user_id=current_user.id,
                    audio_file_id=new_audio.id,
                    subject=chat_subject
                )
                db.session.add(new_chat)
                db.session.commit() # Commit the new chat
                flash('Ses dosyası başarıyla yüklendi ve sohbet oluşturuldu.', 'success')
            else:
                flash('Ses dosyası başarıyla yüklendi. Bu dosya için zaten bir sohbet mevcut.', 'info')
        
        except IntegrityError:
            db.session.rollback()
            current_app.logger.error(f"AudioFile Chat kaydı sırasında IntegrityError: {new_audio.uuid_filename}")
            flash('Ses dosyası yüklendi ancak sohbet oluşturulurken bir veritabanı hatası oluştu.', 'warning')
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"AudioFile Chat kaydı sırasında genel hata: {e} - {new_audio.uuid_filename}")
            flash('Ses dosyası yüklendi ancak sohbet oluşturulurken beklenmedik bir hata oluştu.', 'warning')


        return render_template('result.html', transcription=transcription, summary=summary)
    return render_template('upload_audio.html', form=form)


@main.route('/upload_pdf', methods=['GET', 'POST'])
@login_required
def upload_pdf():
    form = PDFUploadForm()
    if form.validate_on_submit():
        processing_start_time_pdf = now_istanbul_naive() # CAPTURE START TIME

        pdf_file_storage = form.pdf.data
        
        # Ensure upload folder exists for PDFs
        upload_folder = os.path.join(current_app.root_path, 'static', 'uploads', 'pdfs')
        os.makedirs(upload_folder, exist_ok=True)

        # 1) Save PDF to disk with UUID name
        new_filename = save_file_with_uuid(pdf_file_storage, upload_folder)
        full_path = os.path.join(upload_folder, new_filename)
        file_relative_path = os.path.join('uploads', 'pdfs', new_filename).replace('\\', '/')

        # 2) Calculate file size (KB) and attempt to get page count
        size_bytes = os.path.getsize(full_path)
        size_kb = round(size_bytes / 1024.0, 2)
        page_count = None
        try:
            import PyPDF2
            with open(full_path, 'rb') as pdf_file_obj:
                pdf_reader = PyPDF2.PdfReader(pdf_file_obj)
                page_count = len(pdf_reader.pages)
        except Exception as e:
            current_app.logger.warning(f"Could not get page count for {new_filename}: {e}")


        # 3) Extract text from PDF
        try:
            # Ensure the file pointer is at the beginning if extract_text_from_pdf re-opens it
            # or pass the file path as done currently.
            extracted_text = extract_text_from_pdf(full_path) # extract_text_from_pdf uses the path
            if not extracted_text or extracted_text.strip() == "":
                flash('PDF\'den metin çıkarılamadı veya PDF boş.', 'danger')
                try:
                    os.remove(full_path)
                except OSError as e:
                    current_app.logger.error(f"Metin çıkarılamadığı için PDF silinirken hata: {e}")
                return redirect(url_for('main.upload_pdf'))
        except Exception as e:
            flash(f'PDF metni çıkarılırken hata: {str(e)}', 'danger')
            current_app.logger.error(f"PDF metin çıkarma hatası: {e}")
            try:
                os.remove(full_path)
            except OSError as e_del:
                current_app.logger.error(f"Metin çıkarılamadığı için PDF silinirken hata: {e_del}")
            return redirect(url_for('main.upload_pdf'))

        # 4) Summarize extracted text
        summary = process_text(extracted_text, criteria="pdf_summary")
        if summary is None or "error" in summary:
            flash('PDF özeti oluşturulurken bir hata oluştu.', 'danger')
            return redirect(url_for('main.upload_pdf'))

        summary_completed_time_pdf = now_istanbul_naive() # CAPTURE END TIME

        # 5) Save new PDFFile record
        new_pdf_file = PDFFile(
            uuid_filename=new_filename,
            orjinal_filename=pdf_file_storage.filename,
            file_path=file_relative_path,
            extracted_text=extracted_text,
            summary_text=summary, # This is now a JSON object from process_text
            summary_type="pdf_summary", # Explicitly set
            file_size_kb=size_kb,
            page_count=page_count,
            user_id=current_user.id,
            upload_timestamp=processing_start_time_pdf # EXPLICITLY SET upload_timestamp
        )
        new_pdf_file.summary_completed_timestamp = summary_completed_time_pdf
        new_pdf_file.processing_duration_seconds = (new_pdf_file.summary_completed_timestamp - new_pdf_file.upload_timestamp).total_seconds()
            
        db.session.add(new_pdf_file)
        db.session.add(UserActivity(
            user_id=current_user.id,
            activity='PDF dosyası yüklendi ve işlendi',
            timestamp=now_istanbul_naive() # Use Istanbul time
        ))
        
        try:
            db.session.commit() # Commit PDFFile first to get its ID

            # Automatically create a chat for the new PDF
            chat_subject = f"PDF Sohbeti: {new_pdf_file.orjinal_filename[:50]}"
            # Check if a chat already exists (e.g., due to a quick re-upload or race condition)
            existing_chat = Chat.query.filter_by(user_id=current_user.id, pdf_file_id=new_pdf_file.id).first()
            if not existing_chat:
                new_chat = Chat(
                    user_id=current_user.id,
                    pdf_file_id=new_pdf_file.id,
                    subject=chat_subject
                )
                db.session.add(new_chat)
                db.session.commit() # Commit the new chat
            
            flash('PDF dosyası başarıyla işlendi ve kaydedildi. Sohbet oluşturuldu.', 'success')
        except IntegrityError:
            db.session.rollback()
            flash('PDF bilgileri veritabanına kaydedilirken bir hata oluştu. Lütfen tekrar deneyin.', 'danger')
            current_app.logger.error(f"PDFFile veya Chat kaydı sırasında IntegrityError: {new_filename}")
            return redirect(url_for('main.upload_pdf'))
        except Exception as e:
            db.session.rollback()
            flash('PDF kaydedilirken veya sohbet oluşturulurken beklenmedik bir hata oluştu.', 'danger')
            current_app.logger.error(f"PDFFile veya Chat kaydı sırasında genel hata: {e} - {new_filename}")
            return redirect(url_for('main.upload_pdf'))

        # Display on result.html
        return render_template('result.html', 
                               transcription=extracted_text, # For PDF, this is the full text
                               summary=summary, 
                               original_filename=pdf_file_storage.filename,
                               file_type='pdf') # Add file_type to differentiate on result.html if needed
        
    return render_template('upload_pdf.html', form=form)


@main.route('/audio_files')
@login_required
def audio_files():
    audio_files = AudioFile.query.filter_by(user_id=current_user.id).order_by(AudioFile.created_at.desc()).all()
    return render_template('audio_files.html', audio_files=audio_files)


@main.route('/api/audio_files')
@login_required
def api_audio_files():
    # Query for audio files that are not deleted and belong to the current user
    audio_files_query = AudioFile.query.filter_by(user_id=current_user.id, is_deleted=False)
    
    # Order by created_at descending to show newest first by default in the table
    # DataTable will handle its own ordering based on user interaction
    audio_files = audio_files_query.order_by(AudioFile.created_at.desc()).all()
    
    data = []
    new_chats = []
    for audio in audio_files:
        # Check if a chat exists for this audio file
        chat = Chat.query.filter_by(
            user_id=current_user.id,
            audio_file_id=audio.id
        ).first()
        
        if chat is None:
            subject = generate_subject_from_transcription(audio.transcription_text)
            chat = Chat(
                user_id=current_user.id,
                audio_file_id=audio.id,
                subject=subject
            )
            db.session.add(chat)
            new_chats.append(chat)

        data.append({
            'id': audio.id,
            'orjinal_filename': audio.orjinal_filename,
            'summary_type': audio.summary_type,
            'transcription_text': audio.transcription_text,
            'summary_text': audio.summary_text, # Ensure this is serializable (JSON string or dict)
            'created_at': audio.created_at.strftime("%Y-%m-%d %H:%M:%S"),
            'chat_id': chat.id # Pass chat_id to the frontend
        })
    if new_chats:
        db.session.commit()
    return jsonify({'data': data})


@main.route('/pdf_files') # New route for listing PDF files
@login_required
def pdf_files_list():
    # This route just renders the page; data is fetched by DataTables via API
    return render_template('pdf_files.html')

@main.route('/api/pdf_files') # New API endpoint for PDF files
@login_required
def api_pdf_files_list():
    pdf_files_query = PDFFile.query.filter_by(user_id=current_user.id, is_deleted=False)
    pdf_files = pdf_files_query.order_by(PDFFile.created_at.desc()).all()
    
    data = []
    new_chats_for_pdfs = []
    for pdf in pdf_files:
        chat = Chat.query.filter_by(pdf_file_id=pdf.id, user_id=current_user.id).first()
        
        if chat is None:
            # Create a chat if it doesn't exist
            subject = f"PDF Sohbeti: {pdf.orjinal_filename[:50]}"
            chat = Chat(
                user_id=current_user.id,
                pdf_file_id=pdf.id,
                subject=subject
            )
            db.session.add(chat)
            new_chats_for_pdfs.append(chat) # Add to list to commit later

        data.append({
            'id': pdf.id,
            'orjinal_filename': pdf.orjinal_filename,
            'summary_type': pdf.summary_type if hasattr(pdf, 'summary_type') else 'PDF', # Default if not present
            'extracted_text': pdf.extracted_text,
            'summary_text': pdf.summary_text, # Ensure this is serializable
            'created_at': pdf.created_at.strftime("%Y-%m-%d %H:%M:%S"),
            'chat_id': chat.id # chat will always have an id here after creation or fetch
        })

    if new_chats_for_pdfs: # Commit all new chats for PDFs at once
        try:
            db.session.commit()
        except IntegrityError as e:
            db.session.rollback()
            current_app.logger.error(f"IntegrityError during batch chat creation for PDFs: {e}")
            # Handle error appropriately, maybe return an error response or log
            # For now, we'll proceed, but some chats might not be linked if this fails
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"General error during batch chat creation for PDFs: {e}")


    return jsonify({'data': data})


@main.route('/chat/<int:chat_id>', methods=['GET']) # Changed to use chat_id
@login_required
def chat(chat_id):
    chat_instance = Chat.query.filter_by(id=chat_id, user_id=current_user.id).first_or_404()

    source_file = None
    source_type = None

    if chat_instance.audio_file_id:
        source_file = AudioFile.query.filter_by(id=chat_instance.audio_file_id, user_id=current_user.id, is_deleted=False).first_or_404()
        source_type = 'audio'
    elif chat_instance.pdf_file_id:
        source_file = PDFFile.query.filter_by(id=chat_instance.pdf_file_id, user_id=current_user.id, is_deleted=False).first_or_404() # Assuming PDFFile model and is_deleted field
        source_type = 'pdf'
    else:
        # This case should ideally not happen if Chat model has constraints
        flash("Sohbet kaynağı tanımlanmamış.", "danger")
        return redirect(url_for('main.chats'))

    messages = ChatMessage.query.filter_by(chat_id=chat_instance.id).order_by(ChatMessage.timestamp.asc()).all()
    
    # Pass source_file and source_type to template for conditional rendering if needed
    return render_template('chat.html', chat=chat_instance, messages=messages, source_file=source_file, source_type=source_type)


@main.route('/api/chat/<int:chat_id>/send_message', methods=['POST']) # Changed to use chat_id
@login_required
def api_send_chat_message(chat_id):
    chat_instance = Chat.query.filter_by(id=chat_id, user_id=current_user.id).first_or_404()
    
    source_file = None
    if chat_instance.audio_file_id:
        source_file = AudioFile.query.get(chat_instance.audio_file_id)
    elif chat_instance.pdf_file_id:
        source_file = PDFFile.query.get(chat_instance.pdf_file_id)

    if not source_file or source_file.user_id != current_user.id or getattr(source_file, 'is_deleted', False):
        return jsonify({'error': 'İlişkili dosya bulunamadı veya erişilemiyor.'}), 404

    data = request.get_json()
    user_message_text = data.get('message')

    if not user_message_text:
        return jsonify({'error': 'Mesaj boş olamaz.'}), 400

    user_msg = ChatMessage(chat_id=chat_instance.id, sender='user', message=user_message_text, timestamp=now_istanbul_naive()) # Use Istanbul time
    db.session.add(user_msg)
    # db.session.flush() # Not strictly necessary here as commit will handle it.

    # Pass the actual source_file object (AudioFile or PDFFile) to get_ai_response
    ai_response_text = get_ai_response(source_file, user_message_text) # Modified to pass source_file
    ai_msg = ChatMessage(chat_id=chat_instance.id, sender='ai', message=ai_response_text, timestamp=now_istanbul_naive()) # Use Istanbul time
    db.session.add(ai_msg)
    
    chat_instance.updated_at = now_istanbul_naive() # Use Istanbul time
    db.session.add(chat_instance)

    db.session.commit()

    return jsonify({
        'user_message': {
            'text': user_msg.message,
            'sender': user_msg.sender,
            'timestamp': user_msg.timestamp.strftime('%H:%M %d/%m')
        },
        'ai_message': {
            'text': ai_msg.message,
            'sender': ai_msg.sender,
            'timestamp': ai_msg.timestamp.strftime('%H:%M %d/%m')
        }
    }), 200


@main.route('/summaries')
@login_required
def summaries():
    summaries = AudioFile.query.filter_by(user_id=current_user.id, is_deleted=False).order_by(AudioFile.created_at.desc()).all()
    return render_template('summaries.html', summaries=summaries)

    
@main.route('/')
def index():
    # Eğer giriş yapılmamışsa landing page'i göster
    if not current_user.is_authenticated:
        total_users = User.query.count()
        total_audio_files = AudioFile.query.filter_by(is_deleted=False).count()
        total_pdf_files = PDFFile.query.filter_by(is_deleted=False).count()
        total_transactions = total_audio_files + total_pdf_files # Basit bir toplama

        return render_template(
            'landing-page.html',
            user_table_data=[],
            summary_type_usage_data={},
            audio_duration_by_summary_type_processed=[],
            total_users=total_users,
            total_audio_files=total_audio_files,
            total_pdf_files=total_pdf_files,
            total_transactions=total_transactions
        )

    # Girişli kullanıcı için dashboard
    user_stats = get_all_user_statistics(current_user.id)
    user_table_data = []

    # Audio dosyaları
    audio_files = AudioFile.query.filter_by(
        user_id=current_user.id,
        is_deleted=False
    ).order_by(AudioFile.created_at.desc()).all()
    for audio in audio_files:
        chat = Chat.query.filter_by(
            user_id=current_user.id,
            audio_file_id=audio.id
        ).first()
        user_table_data.append({
            'id': audio.id,
            'name': audio.orjinal_filename,
            'type': 'Audio',
            'date': audio.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            'chat_id': chat.id if chat else None,
            'duration_sec': audio.duration_sec # Added duration
        })

    # PDF dosyaları
    pdf_files = PDFFile.query.filter_by(
        user_id=current_user.id,
        is_deleted=False
    ).order_by(PDFFile.created_at.desc()).all()
    for pdf in pdf_files:
        chat = Chat.query.filter_by(
            user_id=current_user.id,
            pdf_file_id=pdf.id
        ).first()
        user_table_data.append({
            'id': pdf.id,
            'name': pdf.orjinal_filename,
            'type': 'PDF',
            'date': pdf.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            'chat_id': chat.id if chat else None,
            'page_count': pdf.page_count # Added page count
        })

    # Tarihe göre sırala (ilk yükleme en üstte)
    user_table_data.sort(key=lambda x: x['date'], reverse=True)

    # Son 5 özetleme süreci için veri hazırla
    last_processed_items = []
    # Audio dosyaları (son 7, işlenmiş olanlar)
    last_audio_files = AudioFile.query.filter(
        AudioFile.user_id == current_user.id,
        AudioFile.is_deleted == False,
        AudioFile.processing_duration_seconds.isnot(None) # Ensure summary is complete
    ).order_by(AudioFile.summary_completed_timestamp.desc()).limit(7).all()
    for audio in last_audio_files:
        last_processed_items.append({
            'name': audio.orjinal_filename,
            'type': 'Audio',
            'processing_time_seconds': audio.processing_duration_seconds,
            'summary_completed_timestamp': audio.summary_completed_timestamp # For sorting
        })

    # PDF dosyaları (son 7, işlenmiş olanlar)
    last_pdf_files = PDFFile.query.filter(
        PDFFile.user_id == current_user.id,
        PDFFile.is_deleted == False,
        PDFFile.processing_duration_seconds.isnot(None) # Ensure summary is complete
    ).order_by(PDFFile.summary_completed_timestamp.desc()).limit(7).all()
    for pdf in last_pdf_files:
        last_processed_items.append({
            'name': pdf.orjinal_filename,
            'type': 'PDF',
            'processing_time_seconds': pdf.processing_duration_seconds,
            'summary_completed_timestamp': pdf.summary_completed_timestamp # For sorting
        })
    
    # Combine and sort by summary completion date, then take top 7
    last_processed_items.sort(key=lambda x: x['summary_completed_timestamp'], reverse=True)
    last_processing_times = last_processed_items[:7]


    # Özet türü kullanım verisini hazırla
    summary_type_usage_data = {}
    if user_stats and 'audio_summary_type_counts' in user_stats:
        audio_summary_counts = user_stats['audio_summary_type_counts']
        total_files = sum(audio_summary_counts.values())
        if total_files > 0:
            chart_items = []
            for summary_type, count_val in audio_summary_counts.items():
                percentage = round((count_val / total_files) * 100, 1)
                chart_items.append({
                    'type': summary_type,
                    'count': count_val,
                    'percentage': percentage
                })
            chart_items.sort(key=lambda x: x['percentage'], reverse=True)
            summary_type_usage_data = {
                'labels': [item['type'] for item in chart_items],
                'percentages': [item['percentage'] for item in chart_items],
                'counts': [item['count'] for item in chart_items]
            }

    return render_template(
        'index.html',
        user=current_user,
        stats=user_stats,
        user_table_data=user_table_data,
        summary_type_usage_data=summary_type_usage_data,
        audio_duration_by_summary_type_processed=prepare_audio_duration_for_radial_charts(user_stats),
        last_processing_times=last_processing_times # Pass the new data
    )

def prepare_audio_duration_for_radial_charts(user_stats):
    processed_data = []
    if user_stats and 'audio_duration_by_summary_type' in user_stats:
        duration_data = user_stats['audio_duration_by_summary_type']
        if not duration_data:
            return []

        total_duration_all_types = sum(duration_data.values())
        
        if total_duration_all_types == 0: # Avoid division by zero if all durations are 0
            for summary_type, duration_sec in duration_data.items():
                processed_data.append({
                    'type': summary_type,
                    'duration_sec': duration_sec,
                    'percentage': 0 
                })
        else:
            for summary_type, duration_sec in duration_data.items():
                percentage = round((duration_sec / total_duration_all_types) * 100) if total_duration_all_types > 0 else 0
                processed_data.append({
                    'type': summary_type,
                    'duration_sec': duration_sec,
                    'percentage': percentage
                })
        
        # Sort by percentage descending to show most prominent first
        processed_data.sort(key=lambda x: x['percentage'], reverse=True)
    return processed_data

@main.route('/upload', methods=['POST'])
def upload():
    if 'file' not in request.files:
        return render_template('index.html', error="İstekte dosya bölümü bulunmuyor.")
    
    file = request.files['file']
    if file.filename == '':
        return render_template('index.html', error="Dosya seçilmedi.")

    transcription = transcribe_file(file)
    if transcription is None:
        return render_template('index.html', error="Döküm oluşturma başarısız oldu.")

    # Use the transcription text to generate a summary via the LLM
    summary = process_text(transcription, criteria="comprehensive_analysis")
    return render_template('result.html', transcription=transcription, summary=summary)


@main.route('/register', methods=['GET', 'POST'])
def register():
    form = RegistrationForm()
    default_photo = 'img/avatar.png'  # The path after static/, e.g. "img/avatar.png"
    
    if form.validate_on_submit():
        if form.photo.data:
            # Build the absolute folder path:
            # e.g. C:\Users\...\myproject\app\static\uploads\profile_pics
            profile_pic_folder = os.path.join(
                current_app.root_path, 
                'static', 
                'uploads', 
                'profile_pics'
            )
            os.makedirs(profile_pic_folder, exist_ok=True)

            new_filename = save_file_with_uuid(form.photo.data, profile_pic_folder)

            # This is the path stored in DB. E.g. "uploads/profile_pics/myphoto.jpg"
            photo_relative_path = os.path.join(
                'uploads', 
                'profile_pics', 
                new_filename
            ).replace("\\", "/")
        else:
            photo_relative_path = default_photo

        hashed_password = generate_password_hash(form.password.data, method='pbkdf2:sha256')
        user = User(
            username=form.username.data,
            email=form.email.data,
            name=form.name.data,
            surname=form.surname.data,
            photo=photo_relative_path,  # Store "uploads/profile_pics/foo.jpg" or "img/avatar.png"
            password=hashed_password
        )
        db.session.add(user)
        
        db.session.commit()
        flash('Hesabınız başarıyla oluşturuldu! Şimdi giriş yapabilirsiniz.', 'success')
        return redirect(url_for('main.login'))
    
    return render_template('register.html', title='Register', form=form)


@main.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        # Attempt to find a user by the email field
        user = User.query.filter(
            or_(User.email == form.email.data, User.username == form.email.data)
        ).first()
        if user and check_password_hash(user.password, form.password.data):
            login_user(user)
            user.last_login = now_istanbul_naive() # Use Istanbul time
            # db.session.commit() # Commit will happen with activity

            activity = UserActivity(
                user_id=user.id,
                activity="Giriş Yapıldı",
                timestamp=now_istanbul_naive() # Use Istanbul time
            )
            db.session.add(activity)
            db.session.add(user) # Ensure user object with updated last_login is added to session
            db.session.commit()
            flash('Başarıyla giriş yapıldı!', 'success')
            return redirect(url_for('main.index'))
        else:
            flash('Giriş Başarısız. Lütfen e-posta ve şifrenizi kontrol edin.', 'danger')
    return render_template('login.html', title='Login', form=form)

@main.route('/chats')
@login_required
def chats():
    chats = Chat.query.filter_by(user_id=current_user.id).order_by(Chat.updated_at.desc()).all()
    return render_template('chats.html', chats=chats)


@main.route('/api/chats')
@login_required
def api_chats():
    chats = Chat.query.filter_by(user_id=current_user.id) \
                     .order_by(Chat.updated_at.desc()) \
                     .all()
    data = []
    for c in chats:
        file_name = ""
        if c.audio_file_id and c.audio_file:
            file_name = c.audio_file.orjinal_filename
        elif c.pdf_file_id and c.pdf_file: # Assuming c.pdf_file relationship exists
            file_name = c.pdf_file.orjinal_filename
            
        data.append({
            'id': c.id,
            'source_file_name': file_name, # Generic name
            'subject': c.subject,
            'created_at': c.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            'chat_url': url_for('main.chat', chat_id=c.id) # Changed to chat_id
        })
    return jsonify({'data': data})


@main.route('/chats/new', methods=['GET', 'POST'])
@login_required
def new_chat():
    form_audio_files = AudioFile.query.filter_by(user_id=current_user.id, is_deleted=False).order_by(AudioFile.orjinal_filename).all()
    # Assuming PDFFile model exists and is populated similarly
    form_pdf_files = PDFFile.query.filter_by(user_id=current_user.id, is_deleted=False).order_by(PDFFile.orjinal_filename).all()


    if request.method == 'POST':
        chat_source_type = request.form.get('chat_source_type')
        subject = request.form.get('subject', '').strip()
        audio_file_id_str = request.form.get('audio_file_id')
        pdf_file_id_str = request.form.get('pdf_file_id')

        selected_file_id_str = None
        source_file_model = None
        source_file_for_chat = None
        chat_kwargs = {'user_id': current_user.id, 'subject': subject}

        if not subject:
            flash('Sohbet konusu gereklidir.', 'danger')
            return render_template('new_chat.html', audio_files=form_audio_files, pdf_files=form_pdf_files, subject=subject, chat_source_type=chat_source_type, audio_file_id_str=audio_file_id_str, pdf_file_id_str=pdf_file_id_str)

        if chat_source_type == 'audio':
            if not audio_file_id_str:
                flash('Ses dosyası seçilmelidir.', 'danger')
                return render_template('new_chat.html', audio_files=form_audio_files, pdf_files=form_pdf_files, subject=subject, chat_source_type=chat_source_type)
            selected_file_id_str = audio_file_id_str
            source_file_model = AudioFile
            chat_kwargs['audio_file_id'] = None # Will be set after validation
        elif chat_source_type == 'pdf':
            if not pdf_file_id_str:
                flash('PDF dosyası seçilmelidir.', 'danger')
                return render_template('new_chat.html', audio_files=form_audio_files, pdf_files=form_pdf_files, subject=subject, chat_source_type=chat_source_type)
            selected_file_id_str = pdf_file_id_str
            source_file_model = PDFFile
            chat_kwargs['pdf_file_id'] = None # Will be set after validation
        else:
            flash('Geçersiz sohbet kaynağı türü.', 'danger')
            return render_template('new_chat.html', audio_files=form_audio_files, pdf_files=form_pdf_files, subject=subject)

        try:
            selected_file_id = int(selected_file_id_str)
        except ValueError:
            flash('Geçersiz dosya ID.', 'danger')
            return render_template('new_chat.html', audio_files=form_audio_files, pdf_files=form_pdf_files, subject=subject, chat_source_type=chat_source_type)

        source_file_for_chat = source_file_model.query.filter_by(id=selected_file_id, user_id=current_user.id, is_deleted=False).first()
        if not source_file_for_chat:
            flash('Seçilen dosya bulunamadı, size ait değil veya silinmiş.', 'danger')
            return render_template('new_chat.html', audio_files=form_audio_files, pdf_files=form_pdf_files, subject=subject, chat_source_type=chat_source_type)

        # Check for existing chat
        existing_chat_query = Chat.query.filter_by(user_id=current_user.id)
        if chat_source_type == 'audio':
            existing_chat = existing_chat_query.filter_by(audio_file_id=selected_file_id).first()
            chat_kwargs['audio_file_id'] = source_file_for_chat.id
        else: # pdf
            existing_chat = existing_chat_query.filter_by(pdf_file_id=selected_file_id).first()
            chat_kwargs['pdf_file_id'] = source_file_for_chat.id
            
        if existing_chat:
            flash('Bu dosya için zaten bir sohbetiniz mevcut. Yönlendiriliyorsunuz.', 'info')
            return redirect(url_for('main.chat', chat_id=existing_chat.id))
        
        # Create new chat
        # Ensure subject is not empty, if it was auto-generated and failed, provide a default
        if not subject:
            if chat_source_type == 'audio' and hasattr(source_file_for_chat, 'transcription_text'):
                subject = generate_subject_from_transcription(source_file_for_chat.transcription_text)
            elif chat_source_type == 'pdf' and hasattr(source_file_for_chat, 'extracted_text'): # Assuming PDFFile has extracted_text
                # You might want a similar generate_subject_from_pdf_text function
                subject = f"PDF Sohbeti: {source_file_for_chat.orjinal_filename[:50]}"
            else:
                subject = "Yeni Sohbet" # Fallback subject
            chat_kwargs['subject'] = subject


        new_chat_instance = Chat(**chat_kwargs)
        db.session.add(new_chat_instance)
        try:
            db.session.commit()
            flash('Yeni sohbet başarıyla oluşturuldu.', 'success')
            return redirect(url_for('main.chat', chat_id=new_chat_instance.id))
        except IntegrityError as e:
            db.session.rollback()
            current_app.logger.error(f"IntegrityError on new chat creation: {e}")
            flash('Sohbet oluşturulurken bir veritabanı hatası oluştu. Lütfen tekrar deneyin.', 'danger')
            # Check again if chat was created by a race condition
            retry_chat_query = Chat.query.filter_by(user_id=current_user.id)
            if chat_source_type == 'audio':
                existing_chat_retry = retry_chat_query.filter_by(audio_file_id=selected_file_id).first()
            else:
                existing_chat_retry = retry_chat_query.filter_by(pdf_file_id=selected_file_id).first()
            if existing_chat_retry:
                 return redirect(url_for('main.chat', chat_id=existing_chat_retry.id))
            return render_template('new_chat.html', audio_files=form_audio_files, pdf_files=form_pdf_files, subject=subject, chat_source_type=chat_source_type, audio_file_id_str=audio_file_id_str, pdf_file_id_str=pdf_file_id_str)


    # For GET request
    source_type_from_query = request.args.get('source_type')
    source_id_from_query_str = request.args.get('source_id')
    source_id_from_query = None
    if source_id_from_query_str:
        try:
            source_id_from_query = int(source_id_from_query_str)
        except ValueError:
            source_id_from_query = None # Invalid ID, ignore

    return render_template('new_chat.html', 
                           audio_files=form_audio_files, 
                           pdf_files=form_pdf_files,
                           prefill_source_type=source_type_from_query,
                           prefill_source_id=source_id_from_query)



@main.route('/logout')
def logout():
    logout_user()
    return redirect(url_for('main.index'))


@main.route('/profile')
@login_required
def profile():
    activities = UserActivity.query.filter_by(user_id=current_user.id).order_by(UserActivity.timestamp.desc()).all()
    return render_template('profile.html', user=current_user, activities=activities)


@main.route('/edit_profile', methods=['GET', 'POST'])
@login_required
def edit_profile():
    delete_form = DeleteAccountForm()
    edit_form = EditProfileForm(obj=current_user) # Populate form initially

    if edit_form.validate_on_submit():
        # Handle photo upload if a new photo was provided
        if edit_form.photo.data:
            folder = os.path.join(current_app.root_path, 'static', 'uploads', 'profile_pics')
            os.makedirs(folder, exist_ok=True)
            new_filename = save_file_with_uuid(edit_form.photo.data, folder)
            # Construct the relative path for DB storage
            photo_relative_path = os.path.join('uploads', 'profile_pics', new_filename).replace("\\", "/")
            current_user.photo = photo_relative_path
            db.session.add(UserActivity(
                user_id=current_user.id,
                activity="Profil resmi değiştirildi",
                timestamp=now_istanbul_naive() # Use Istanbul time
            ))
            # Don't commit yet, commit all changes together at the end

        # Update username if changed
        if edit_form.username.data != current_user.username:
            activity = UserActivity(
                user_id=current_user.id,
                activity=f"Kullanıcı adı {current_user.username} iken {edit_form.username.data} olarak değiştirildi",
                timestamp=now_istanbul_naive() # Use Istanbul time
            )
            current_user.username = edit_form.username.data
            db.session.add(activity)

        # Update name if changed
        if edit_form.name.data != current_user.name:
            activity = UserActivity(
                user_id=current_user.id,
                activity=f"İsim {current_user.name} iken {edit_form.name.data} olarak değiştirildi",
                timestamp=now_istanbul_naive() # Use Istanbul time
            )
            current_user.name = edit_form.name.data
            db.session.add(activity)

        # Update surname if changed
        if edit_form.surname.data != current_user.surname:
            activity = UserActivity(
                user_id=current_user.id,
                activity=f"Soyadı {current_user.surname} iken {edit_form.surname.data} olarak değiştirildi",
                timestamp=now_istanbul_naive() # Use Istanbul time
            )
            current_user.surname = edit_form.surname.data
            db.session.add(activity)

        # Commit all changes (photo + other fields) together
        db.session.commit()
        flash('Profiliniz başarıyla güncellendi!', 'success')
        return redirect(url_for('main.profile'))
    elif request.method == 'GET':
        # For GET requests, populate the form with current user data
        # This is now handled by passing obj=current_user during form instantiation
        pass # No extra action needed here for GET

    # If form validation fails or it's a GET request, render the template
    return render_template('edit_profile.html', title='Edit Profile', edit_form=edit_form, delete_form=delete_form, user=current_user)

@main.route('/change_password', methods=['GET', 'POST'])
@login_required
def change_password():
    form = ChangePasswordForm()
    if form.validate_on_submit():
        if check_password_hash(current_user.password, form.old_password.data):
            hashed_password = generate_password_hash(form.new_password.data, method='pbkdf2:sha256')
            current_user.password = hashed_password
            activity = UserActivity(
                user_id=current_user.id,
                activity="Şifre değiştirildi",
                timestamp=now_istanbul_naive() # Use Istanbul time
            )
            db.session.add(activity)
            db.session.commit()
            flash('Şifreniz başarıyla değiştirildi!', 'success')
            return redirect(url_for('main.profile'))
        else:
            flash('Mevcut şifre yanlış.', 'danger')
    return render_template('change_password.html', title='Change Password', form=form)



@main.route('/delete_account', methods=['POST'])
@login_required
def delete_account():
    form = DeleteAccountForm()
    if not form.validate_on_submit():
        flash('Hesap devre dışı bırakma işlemini onaylamanız gerekir.', 'danger')
        return redirect(url_for('main.edit_profile'))

    user = current_user._get_current_object()

    # 1) Delete every chat’s messages, then chats themselves
    for chat in list(user.chats):
        for msg in list(chat.messages):
            db.session.delete(msg)
        db.session.delete(chat)

    # 2) Now that no Chat holds onto an AudioFile, you can delete audio files
    for audio in list(user.audio_files):
        db.session.delete(audio)

    # 3) Delete activities
    for act in list(user.user_activities):
        db.session.delete(act)

    # 4) Finally log out and delete the user
    logout_user()
    db.session.delete(user)
    db.session.commit()

    flash('Hesabınız ve ilişkili tüm veriler kalıcı olarak silindi.', 'success')
    return redirect(url_for('main.index'))


@main.route('/statistics')
@login_required
def statistics():
    user_stats = get_all_user_statistics(current_user.id)
    # The daily_audio_upload_counts is a dict, convert its keys (dates) and values (counts)
    # to separate lists for Chart.js if you plan to use it directly in the template.
    # For now, we'll pass it as is.
    return render_template('statistics.html', stats=user_stats, user=current_user)
