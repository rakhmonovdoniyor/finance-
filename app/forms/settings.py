from flask_wtf import FlaskForm
from wtforms import PasswordField, SelectField, SubmitField
from wtforms.fields import SelectChoice
from wtforms.validators import DataRequired, EqualTo, Length

from app.services.money import CURRENCIES


class CurrencySettingsForm(FlaskForm):
    preferred_currency = SelectField("Preferred currency", choices=[SelectChoice(value=code, label=code) for code in CURRENCIES], validators=[DataRequired()])
    submit = SubmitField("Save currency")


class PasswordSettingsForm(FlaskForm):
    current_password = PasswordField("Current password", validators=[DataRequired()])
    new_password = PasswordField("New password", validators=[DataRequired(), Length(min=8, max=128)])
    confirm_password = PasswordField("Confirm new password", validators=[DataRequired(), EqualTo("new_password", message="Passwords must match.")])
    submit = SubmitField("Change password")


class DeleteAccountForm(FlaskForm):
    current_password = PasswordField("Current password", validators=[DataRequired()])
    submit = SubmitField("Delete account")
