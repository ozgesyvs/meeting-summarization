import re
import base64
from flask_wtf import FlaskForm
from flask_wtf.file import FileAllowed
from wtforms import FileField, PasswordField, StringField, SubmitField, SelectField, BooleanField
from wtforms.validators import DataRequired, Email, EqualTo, Length, ValidationError
from werkzeug.security import check_password_hash

from app.models import User
from flask_login import current_user

class RegistrationForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired(), Length(min=4, max=100)])
    email = StringField('Email', validators=[DataRequired(), Email()])
    name = StringField('Name', validators=[DataRequired(), Length(min=2, max=100)])
    surname = StringField('Surname', validators=[DataRequired(), Length(min=2, max=100)])
    photo = FileField('Photo', validators=[FileAllowed(['jpg', 'jpeg', 'png'])])
    password = PasswordField('Password', validators=[DataRequired(), Length(min=6, max=100)])
    confirm_password = PasswordField('Confirm Password', validators=[DataRequired(), EqualTo('password')])
    submit = SubmitField('Sign Up')

    def validate_username(self, username):
        user = User.query.filter_by(username=username.data).first()
        if user:
            raise ValidationError('This username is already taken. Please choose a different one.')

    def validate_email(self, email):
        user = User.query.filter_by(email=email.data).first()
        if user:
            raise ValidationError('This email is already taken. Please choose a different one.')


class LoginForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])
    submit = SubmitField('Login')


class EditProfileForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired(), Length(min=4, max=100)])
    email = StringField('Email', validators=[DataRequired(), Email()])
    name = StringField('Name', validators=[DataRequired(), Length(min=2, max=100)])
    surname = StringField('Surname', validators=[DataRequired(), Length(min=2, max=100)])
    photo = FileField('Photo', validators=[FileAllowed(['jpg', 'jpeg', 'png'])])
    submit = SubmitField('Güncelle')

    def validate_username(self, username):
        # Only check if username changed
        if username.data != current_user.username:
            user = User.query.filter_by(username=username.data).first()
            if user:
                raise ValidationError('This username is already taken. Please choose a different one.')

    def validate_email(self, email):
        # Only check if email changed
        if email.data != current_user.email:
            user = User.query.filter_by(email=email.data).first()
            if user:
                raise ValidationError('This email is already taken. Please choose a different one.')


class ChangePasswordForm(FlaskForm):
    old_password = PasswordField('Old Password', validators=[DataRequired()])
    new_password = PasswordField('New Password', validators=[DataRequired(), Length(min=6, max=100)])
    confirm_new_password = PasswordField('Confirm New Password', validators=[DataRequired(), EqualTo('new_password')])
    submit = SubmitField('Change Password')

    def validate_old_password(self, old_password):
        if not check_password_hash(current_user.password, old_password.data):
            raise ValidationError('Old password is incorrect.')


class AudioUploadForm(FlaskForm):
    audio = FileField('Upload Audio', validators=[DataRequired("Audio file is required!"), FileAllowed(['mp3', 'wav'], "Only mp3 and wav files are allowed!")])
    prompt = SelectField('Konu Seçiniz', choices=[
        ('meeting_summary', 'Toplantı Özeti'),
        ('education_summary', 'Eğitim Özeti'),
        ('interview_summary', 'Röportaj/Mülakat Özeti'),
        ('comprehensive_analysis', 'Kapsamlı Analiz')
    ],
    validators=[DataRequired("Konu seçmek gereklidir!")])
    submit = SubmitField('Upload Audio')
    
    
    
class DeleteAccountForm(FlaskForm):
    confirm = BooleanField('Hesabımın silinmesini onaylıyorum', validators=[DataRequired()])
    submit = SubmitField('Hesabı Sil')


class PDFUploadForm(FlaskForm):
    pdf = FileField('Upload PDF', validators=[DataRequired("PDF file is required!"), FileAllowed(['pdf'], "Only PDF files are allowed!")])
    # Potentially add a prompt/criteria select field here if different summarization styles are needed for PDFs
    # For now, we'll assume a general summarization.
    submit = SubmitField('Upload PDF and Summarize')
