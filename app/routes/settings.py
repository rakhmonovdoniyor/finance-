from __future__ import annotations

from flask import Blueprint, flash, redirect, render_template, url_for
from flask_login import current_user, login_required, logout_user

from app.extensions import db
from app.forms import CurrencySettingsForm, DeleteAccountForm, PasswordSettingsForm


settings_bp = Blueprint("settings", __name__, url_prefix="/settings")


@settings_bp.get("/")
@login_required
def index():
    return render_template(
        "settings/index.html",
        currency_form=CurrencySettingsForm(preferred_currency=current_user.preferred_currency),
        password_form=PasswordSettingsForm(),
        delete_form=DeleteAccountForm(),
    )


@settings_bp.post("/currency")
@login_required
def update_currency():
    form = CurrencySettingsForm()
    if form.validate_on_submit():
        current_user.preferred_currency = form.preferred_currency.data
        db.session.commit()
        flash("Preferred currency updated.", "success")
    return redirect(url_for("settings.index"))


@settings_bp.post("/password")
@login_required
def update_password():
    form = PasswordSettingsForm()
    if form.validate_on_submit() and current_user.check_password(form.current_password.data):
        current_user.set_password(form.new_password.data)
        db.session.commit()
        flash("Password updated.", "success")
        return redirect(url_for("settings.index"))
    flash("Current password is incorrect or the new password is invalid.", "danger")
    return redirect(url_for("settings.index"))


@settings_bp.post("/delete")
@login_required
def delete_account():
    form = DeleteAccountForm()
    if not form.validate_on_submit() or not current_user.check_password(form.current_password.data):
        flash("Current password is incorrect.", "danger")
        return redirect(url_for("settings.index"))
    user = current_user._get_current_object()
    logout_user()
    db.session.delete(user)
    db.session.commit()
    flash("Your account and its data were deleted.", "success")
    return redirect(url_for("auth.register"))
