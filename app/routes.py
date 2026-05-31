from datetime import date, timedelta
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from .models import Car, Inquiry, User, Favorite, Appointment, Review, Admin
from . import db

main_bp = Blueprint('main', __name__)


def get_current_user():
    if current_user.is_authenticated:
        return current_user._get_current_object()
    return None


def get_favorite_car_ids():
    real_user = get_current_user()
    if real_user and isinstance(real_user, User):
        return [f.car_id for f in real_user.favorites]
    return []


def is_user(obj):
    return isinstance(obj, User)


@main_bp.context_processor
def inject_globals():
    favorite_ids = get_favorite_car_ids()
    real_user = get_current_user()
    is_user_logged_in = isinstance(real_user, User) if real_user else False
    return {
        'favorite_car_ids': favorite_ids,
        'is_user': is_user_logged_in,
        'current_username': real_user.username if (real_user and is_user_logged_in) else '',
        'current_user_phone': real_user.phone if (real_user and is_user_logged_in) else '',
    }


@main_bp.route('/register', methods=['GET', 'POST'])
def register():
    real_user = get_current_user()
    if real_user and isinstance(real_user, User):
        return redirect(url_for('main.index'))
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        phone = request.form.get('phone', '').strip()

        if not username or not password:
            flash('请填写用户名和密码', 'error')
            return render_template('register.html')

        existing = User.query.filter_by(username=username).first()
        if existing:
            flash('用户名已存在', 'error')
            return render_template('register.html')

        user = User(username=username, password=generate_password_hash(password), phone=phone)
        db.session.add(user)
        db.session.commit()
        login_user(user)
        flash('注册成功！', 'success')
        return redirect(url_for('main.index'))

    return render_template('register.html')


@main_bp.route('/login', methods=['GET', 'POST'])
def login():
    real_user = get_current_user()
    if real_user and isinstance(real_user, User):
        return redirect(url_for('main.index'))
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()

        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password, password):
            login_user(user)
            next_page = request.args.get('next')
            return redirect(next_page or url_for('main.index'))
        flash('用户名或密码错误', 'error')

    return render_template('login.html')


@main_bp.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('main.index'))


@main_bp.route('/')
def index():
    page = request.args.get('page', 1, type=int)
    per_page = 9
    keyword = request.args.get('keyword', '').strip()
    brand = request.args.get('brand', '').strip()
    min_price = request.args.get('min_price', type=float)
    max_price = request.args.get('max_price', type=float)

    query = Car.query.filter_by(is_active=True)

    if keyword:
        query = query.filter(
            db.or_(
                Car.brand.contains(keyword),
                Car.model.contains(keyword),
                Car.description.contains(keyword),
            )
        )
    if brand:
        query = query.filter(Car.brand == brand)
    if min_price is not None:
        query = query.filter(Car.price >= min_price)
    if max_price is not None:
        query = query.filter(Car.price <= max_price)

    pagination = query.order_by(Car.created_at.desc()).paginate(page=page, per_page=per_page, error_out=False)
    cars = pagination.items
    brands = db.session.query(Car.brand).filter_by(is_active=True).distinct().all()
    brands = [b[0] for b in brands]

    compare_ids = session.get('compare_list', [])

    return render_template('index.html', cars=cars, pagination=pagination,
                           brands=brands, keyword=keyword, selected_brand=brand,
                           min_price=min_price, max_price=max_price,
                           compare_list=compare_ids)


@main_bp.route('/car/<int:car_id>')
def car_detail(car_id):
    car = Car.query.get_or_404(car_id)
    car.view_count += 1
    db.session.commit()

    is_favorited = False
    has_reviewed = False
    real_user = get_current_user()
    if real_user and isinstance(real_user, User):
        is_favorited = Favorite.query.filter_by(user_id=real_user.id, car_id=car_id).first() is not None
        has_reviewed = Review.query.filter_by(user_id=real_user.id, car_id=car_id).first() is not None

    compare_ids = session.get('compare_list', [])
    all_images = car.get_all_images()

    return render_template('car_detail.html', car=car, is_favorited=is_favorited,
                           has_reviewed=has_reviewed, compare_list=compare_ids,
                           all_images=all_images)


@main_bp.route('/car/<int:car_id>/inquiry', methods=['GET', 'POST'])
def inquiry(car_id):
    car = Car.query.get_or_404(car_id)

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        phone = request.form.get('phone', '').strip()
        message = request.form.get('message', '').strip()

        if not name or not phone:
            flash('请填写姓名和联系电话', 'error')
            return render_template('inquiry.html', car=car)

        real_user = get_current_user()
        user_id = real_user.id if (real_user and isinstance(real_user, User)) else None

        inq = Inquiry(car_id=car.id, user_id=user_id, name=name, phone=phone, message=message, type='inquiry')
        db.session.add(inq)
        db.session.commit()
        flash('咨询提交成功，我们会尽快联系您！', 'success')
        return redirect(url_for('main.car_detail', car_id=car.id))

    return render_template('inquiry.html', car=car)


@main_bp.route('/car/<int:car_id>/appointment', methods=['GET', 'POST'])
@login_required
def appointment(car_id):
    car = Car.query.get_or_404(car_id)

    time_slots = ['09:00', '10:00', '11:00', '14:00', '15:00', '16:00', '17:00']

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        phone = request.form.get('phone', '').strip()
        appointment_date = request.form.get('appointment_date', '').strip()
        appointment_time = request.form.get('appointment_time', '').strip()
        message = request.form.get('message', '').strip()

        if not name or not phone or not appointment_date or not appointment_time:
            flash('请填写完整信息', 'error')
            return render_template('appointment.html', car=car, time_slots=time_slots)

        real_user = get_current_user()
        user_id = real_user.id if (real_user and isinstance(real_user, User)) else None

        from datetime import datetime
        appt_date = datetime.strptime(appointment_date, '%Y-%m-%d').date()

        appt = Appointment(
            car_id=car.id, user_id=user_id, name=name, phone=phone,
            appointment_date=appt_date,
            appointment_time=appointment_time,
            message=message,
            status='pending'
        )
        db.session.add(appt)
        db.session.commit()
        flash('预约提交成功，我们会尽快确认！', 'success')
        return redirect(url_for('main.car_detail', car_id=car.id))

    return render_template('appointment.html', car=car, time_slots=time_slots)


@main_bp.route('/car/<int:car_id>/favorite', methods=['POST'])
@login_required
def toggle_favorite(car_id):
    car = Car.query.get_or_404(car_id)
    fav = Favorite.query.filter_by(user_id=current_user.id, car_id=car_id).first()
    if fav:
        db.session.delete(fav)
        flash('已取消收藏', 'success')
    else:
        fav = Favorite(user_id=current_user.id, car_id=car_id)
        db.session.add(fav)
        flash('已添加到收藏', 'success')
    db.session.commit()
    return redirect(request.referrer or url_for('main.car_detail', car_id=car_id))


@main_bp.route('/car/<int:car_id>/review', methods=['GET', 'POST'])
@login_required
def add_review(car_id):
    car = Car.query.get_or_404(car_id)

    existing = Review.query.filter_by(user_id=current_user.id, car_id=car_id).first()
    if existing:
        flash('您已经评价过此车辆', 'error')
        return redirect(url_for('main.car_detail', car_id=car_id))

    if request.method == 'POST':
        rating = request.form.get('rating', type=int)
        car_rating = request.form.get('car_rating', type=int)
        service_rating = request.form.get('service_rating', type=int)
        content = request.form.get('content', '').strip()

        if not rating or not car_rating or not service_rating:
            flash('请填写所有评分项', 'error')
            return render_template('review.html', car=car)

        review = Review(
            car_id=car.id, user_id=current_user.id,
            rating=rating, car_rating=car_rating,
            service_rating=service_rating, content=content
        )
        db.session.add(review)
        db.session.commit()
        flash('评价提交成功！', 'success')
        return redirect(url_for('main.car_detail', car_id=car_id))

    return render_template('review.html', car=car)


@main_bp.route('/profile')
@login_required
def profile():
    real_user = get_current_user()
    if not (real_user and isinstance(real_user, User)):
        return redirect(url_for('main.login'))
    user_inquiries = Inquiry.query.filter_by(user_id=real_user.id).order_by(Inquiry.created_at.desc()).all()
    user_appointments = Appointment.query.filter_by(user_id=real_user.id).order_by(Appointment.created_at.desc()).all()
    user_reviews = Review.query.filter_by(user_id=real_user.id).order_by(Review.created_at.desc()).all()
    user_favorites = [f.car for f in real_user.favorites]
    return render_template('profile.html',
                           inquiries=user_inquiries,
                           appointments=user_appointments,
                           reviews=user_reviews,
                           favorites=user_favorites)


@main_bp.route('/compare/add/<int:car_id>', methods=['POST'])
def add_to_compare(car_id):
    car = Car.query.get_or_404(car_id)
    compare_list = session.get('compare_list', [])
    if car_id not in compare_list:
        if len(compare_list) >= 3:
            flash('最多只能对比3辆车', 'error')
        else:
            compare_list.append(car_id)
            session['compare_list'] = compare_list
            flash('已添加到对比', 'success')
    return redirect(request.referrer or url_for('main.index'))


@main_bp.route('/compare/remove/<int:car_id>', methods=['POST'])
def remove_from_compare(car_id):
    compare_list = session.get('compare_list', [])
    if car_id in compare_list:
        compare_list.remove(car_id)
        session['compare_list'] = compare_list
        flash('已从对比中移除', 'success')
    return redirect(request.referrer or url_for('main.compare'))


@main_bp.route('/compare')
def compare():
    compare_ids = session.get('compare_list', [])
    cars = Car.query.filter(Car.id.in_(compare_ids)).all()

    stats = {}
    if cars:
        stats['min_year'] = min(c.year for c in cars)
        stats['max_year'] = max(c.year for c in cars)
        stats['min_mileage'] = min(c.mileage for c in cars)
        stats['max_mileage'] = max(c.mileage for c in cars)
        stats['min_price'] = min(c.price for c in cars)
        stats['max_price'] = max(c.price for c in cars)
        stats['avg_ratings'] = {c.id: c.avg_rating() for c in cars}
        stats['max_rating'] = max(stats['avg_ratings'].values()) if any(v > 0 for v in stats['avg_ratings'].values()) else 0
        stats['review_counts'] = {c.id: len(c.reviews) for c in cars}

    return render_template('compare.html', cars=cars, stats=stats)


@main_bp.route('/compare/clear', methods=['POST'])
def clear_compare():
    session['compare_list'] = []
    flash('对比列表已清空', 'success')
    return redirect(url_for('main.compare'))
