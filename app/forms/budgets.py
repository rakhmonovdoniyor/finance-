from datetime import date

from flask_wtf import FlaskForm
from wtforms import IntegerField, SelectField, StringField, SubmitField
from wtforms.fields import SelectChoice
from wtforms.validators import DataRequired, NumberRange

from app.services.money import CURRENCIES


class BudgetForm(FlaskForm):
    amount = StringField("Budget amount", validators=[DataRequired()])
    currency = SelectField("Currency", choices=[SelectChoice(value=code, label=code) for code in CURRENCIES], validators=[DataRequired()])
    category_id = SelectField("Category", coerce=int, choices=[SelectChoice(value=0, label="Overall monthly budget")], validators=[DataRequired()])
    month = IntegerField("Month", default=lambda: date.today().month, validators=[DataRequired(), NumberRange(min=1, max=12)])
    year = IntegerField("Year", default=lambda: date.today().year, validators=[DataRequired(), NumberRange(min=2000, max=9999)])
    submit = SubmitField("Save budget")
