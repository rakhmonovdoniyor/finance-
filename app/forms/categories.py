from flask_wtf import FlaskForm
from wtforms import SelectField, StringField, SubmitField
from wtforms.fields import SelectChoice
from wtforms.validators import DataRequired, Length, Regexp

from app.services.category_service import CATEGORY_COLORS, CATEGORY_ICONS


class CategoryForm(FlaskForm):
    name = StringField("Name", validators=[DataRequired(), Length(min=1, max=80)])
    type = SelectField(
        "Type",
        choices=[SelectChoice(value="income", label="Income"), SelectChoice(value="expense", label="Expense")],
        validators=[DataRequired()],
    )
    color = SelectField("Color", choices=[SelectChoice(value=color, label=color) for color in CATEGORY_COLORS], validators=[DataRequired()])
    icon = SelectField(
        "Icon",
        choices=[SelectChoice(value=icon, label=icon.replace("-", " ").title()) for icon in CATEGORY_ICONS],
        validators=[DataRequired()],
    )
    submit = SubmitField("Save category")
