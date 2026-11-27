from __future__ import annotations

from datetime import date

from flask_wtf import FlaskForm
from wtforms import DateField, SelectField, StringField, SubmitField, TextAreaField
from wtforms.fields import SelectChoice
from wtforms.validators import DataRequired, Length

from app.services.money import CURRENCIES


class TransactionForm(FlaskForm):
    title = StringField("Title", validators=[DataRequired(), Length(max=160)])
    amount = StringField("Amount", validators=[DataRequired(), Length(max=30)])
    type = SelectField(
        "Type",
        choices=[SelectChoice(value="expense", label="Expense"), SelectChoice(value="income", label="Income")],
        validators=[DataRequired()],
    )
    category_id = SelectField("Category", coerce=int, validators=[DataRequired()])
    currency = SelectField(
        "Currency", choices=[SelectChoice(value=code, label=code) for code in CURRENCIES], validators=[DataRequired()]
    )
    description = TextAreaField("Description", validators=[Length(max=2000)])
    transaction_date = DateField("Date", format="%Y-%m-%d", default=date.today, validators=[DataRequired()])
    submit = SubmitField("Save transaction")
