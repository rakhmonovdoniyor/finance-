from __future__ import annotations

from sqlalchemy.exc import IntegrityError
from flask import Blueprint, abort, flash, redirect, render_template, url_for
from flask_login import current_user, login_required

from app.extensions import db
from app.forms import CategoryForm
from app.models import Category
from app.services.category_service import category_is_in_use, custom_category_or_none


categories_bp = Blueprint("categories", __name__, url_prefix="/categories")


@categories_bp.get("/")
@login_required
def index():
    system_categories = Category.query.filter_by(user_id=None).order_by(Category.type, Category.name).all()
    custom_categories = Category.query.filter_by(user_id=current_user.id).order_by(Category.type, Category.name).all()
    return render_template("categories/index.html", system_categories=system_categories, custom_categories=custom_categories)


@categories_bp.route("/new", methods=["GET", "POST"])
@login_required
def create():
    form = CategoryForm()
    if form.validate_on_submit():
        category = Category(
            user_id=current_user.id,
            name=form.name.data.strip(),
            type=form.type.data,
            color=form.color.data,
            icon=form.icon.data,
        )
        db.session.add(category)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            form.name.errors.append("You already have a category with this name and type.")
        else:
            flash("Category created.", "success")
            return redirect(url_for("categories.index"))
    return render_template("categories/form.html", form=form, page_title="New category")


@categories_bp.route("/<int:category_id>/edit", methods=["GET", "POST"])
@login_required
def edit(category_id: int):
    category = custom_category_or_none(category_id, current_user.id)
    if category is None:
        abort(404)
    form = CategoryForm(obj=category)
    if form.validate_on_submit():
        if category_is_in_use(category) and form.type.data != category.type:
            form.type.errors.append("A category in use cannot change between income and expense.")
        else:
            category.name = form.name.data.strip()
            category.type = form.type.data
            category.color = form.color.data
            category.icon = form.icon.data
            try:
                db.session.commit()
            except IntegrityError:
                db.session.rollback()
                form.name.errors.append("You already have a category with this name and type.")
            else:
                flash("Category updated.", "success")
                return redirect(url_for("categories.index"))
    return render_template("categories/form.html", form=form, page_title="Edit category")


@categories_bp.post("/<int:category_id>/delete")
@login_required
def delete(category_id: int):
    category = custom_category_or_none(category_id, current_user.id)
    if category is None:
        abort(404)
    if category_is_in_use(category):
        flash("This category is in use and cannot be deleted.", "danger")
    else:
        db.session.delete(category)
        db.session.commit()
        flash("Category deleted.", "success")
    return redirect(url_for("categories.index"))
