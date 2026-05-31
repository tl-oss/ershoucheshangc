from functools import wraps
from datetime import datetime, timedelta
import os
import uuid
from io import BytesIO
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app, abort, make_response
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from .models import Admin, Car, Inquiry, Appointment, CarImage
from . import db, login_manager

admin_bp = Blueprint('admin', __name__)


def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            return redirect(url_for('admin.login'))
        if not isinstance(current_user, Admin):
            abort(403)
        return f(*args, **kwargs)
    return decorated_function


def get_real_admin():
    if current_user.is_authenticated and isinstance(current_user, Admin):
        return current_user
    return None


@admin_bp.route('/login', methods=['GET', 'POST'])
def login():
    real_admin = get_real_admin()
    if real_admin:
        return redirect(url_for('admin.dashboard'))
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        admin = Admin.query.filter_by(username=username).first()
        if admin and check_password_hash(admin.password, password):
            login_user(admin)
            return redirect(url_for('admin.dashboard'))
        flash('用户名或密码错误', 'error')
    return render_template('admin/login.html')


@admin_bp.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('admin.login'))


@admin_bp.route('/')
@login_required
@admin_required
def dashboard():
    total_cars = Car.query.count()
    active_cars = Car.query.filter_by(status='active').count()
    sold_cars = Car.query.filter_by(status='sold').count()
    reserved_cars = Car.query.filter_by(status='reserved').count()
    total_inquiries = Inquiry.query.count()
    total_appointments = Appointment.query.count()
    pending_appointments = Appointment.query.filter_by(status='pending').count()

    popular_cars = Car.query.order_by(Car.view_count.desc()).limit(10).all()

    total_views = db.session.query(db.func.sum(Car.view_count)).scalar() or 0

    inquiry_trend = []
    appointment_trend = []
    today = datetime.utcnow().date()
    for i in range(6, -1, -1):
        day = today - timedelta(days=i)
        inq_count = Inquiry.query.filter(
            db.func.date(Inquiry.created_at) == day
        ).count()
        appt_count = Appointment.query.filter(
            db.func.date(Appointment.created_at) == day
        ).count()
        inquiry_trend.append({'date': day.strftime('%m-%d'), 'count': inq_count})
        appointment_trend.append({'date': day.strftime('%m-%d'), 'count': appt_count})

    brand_stats = db.session.query(
        Car.brand,
        db.func.count(Car.id)
    ).group_by(Car.brand).all()

    recent_inquiries = Inquiry.query.order_by(Inquiry.created_at.desc()).limit(5).all()
    recent_appointments = Appointment.query.order_by(Appointment.created_at.desc()).limit(5).all()

    return render_template('admin/dashboard.html',
                           total_cars=total_cars,
                           active_cars=active_cars,
                           sold_cars=sold_cars,
                           reserved_cars=reserved_cars,
                           total_inquiries=total_inquiries,
                           total_appointments=total_appointments,
                           pending_appointments=pending_appointments,
                           total_views=total_views,
                           popular_cars=popular_cars,
                           inquiry_trend=inquiry_trend,
                           appointment_trend=appointment_trend,
                           brand_stats=brand_stats,
                           recent_inquiries=recent_inquiries,
                           recent_appointments=recent_appointments)


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in {'png', 'jpg', 'jpeg', 'gif', 'webp'}


def save_image(file):
    if file and allowed_file(file.filename):
        ext = file.filename.rsplit('.', 1)[1].lower()
        filename = f"{uuid.uuid4().hex}.{ext}"
        filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        return filename
    return None


@admin_bp.route('/cars')
@login_required
@admin_required
def cars():
    page = request.args.get('page', 1, type=int)
    status = request.args.get('status', 'all')
    query = Car.query
    if status != 'all':
        query = query.filter_by(status=status)
    pagination = query.order_by(Car.created_at.desc()).paginate(page=page, per_page=10, error_out=False)
    return render_template('admin/cars.html', pagination=pagination, cars=pagination.items, status=status)


@admin_bp.route('/cars/add', methods=['GET', 'POST'])
@login_required
@admin_required
def add_car():
    if request.method == 'POST':
        brand = request.form.get('brand', '').strip()
        model = request.form.get('model', '').strip()
        year = request.form.get('year', type=int)
        mileage = request.form.get('mileage', type=float)
        price = request.form.get('price', type=float)
        description = request.form.get('description', '').strip()
        status = request.form.get('status', 'active')

        image_filename = 'default.jpg'
        file = request.files.get('image')
        saved = save_image(file)
        if saved:
            image_filename = saved

        car = Car(brand=brand, model=model, year=year, mileage=mileage,
                  price=price, description=description, image=image_filename,
                  status=status, is_active=(status == 'active'))

        if status == 'sold':
            car.sold_date = datetime.utcnow()

        db.session.add(car)
        db.session.commit()

        files = request.files.getlist('gallery_images')
        for file in files:
            if file and allowed_file(file.filename):
                saved = save_image(file)
                if saved:
                    img = CarImage(car_id=car.id, filename=saved)
                    db.session.add(img)
        db.session.commit()

        flash('车辆添加成功', 'success')
        return redirect(url_for('admin.cars'))

    return render_template('admin/car_form.html', car=None)


@admin_bp.route('/cars/<int:car_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_car(car_id):
    car = Car.query.get_or_404(car_id)
    if request.method == 'POST':
        car.brand = request.form.get('brand', '').strip()
        car.model = request.form.get('model', '').strip()
        car.year = request.form.get('year', type=int)
        car.mileage = request.form.get('mileage', type=float)
        car.price = request.form.get('price', type=float)
        car.description = request.form.get('description', '').strip()
        old_status = car.status
        car.status = request.form.get('status', 'active')
        car.is_active = (car.status == 'active')

        if old_status != 'sold' and car.status == 'sold':
            car.sold_date = datetime.utcnow()
        elif old_status == 'sold' and car.status != 'sold':
            car.sold_date = None

        file = request.files.get('image')
        saved = save_image(file)
        if saved:
            if car.image != 'default.jpg':
                old_path = os.path.join(current_app.config['UPLOAD_FOLDER'], car.image)
                if os.path.exists(old_path):
                    os.remove(old_path)
            car.image = saved

        files = request.files.getlist('gallery_images')
        for file in files:
            if file and allowed_file(file.filename):
                saved = save_image(file)
                if saved:
                    img = CarImage(car_id=car.id, filename=saved)
                    db.session.add(img)

        db.session.commit()
        flash('车辆信息已更新', 'success')
        return redirect(url_for('admin.cars'))

    return render_template('admin/car_form.html', car=car)


@admin_bp.route('/cars/<int:car_id>/images/<int:image_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_car_image(car_id, image_id):
    car = Car.query.get_or_404(car_id)
    img = CarImage.query.get_or_404(image_id)
    if img.car_id != car_id:
        abort(404)

    old_path = os.path.join(current_app.config['UPLOAD_FOLDER'], img.filename)
    if os.path.exists(old_path):
        os.remove(old_path)

    db.session.delete(img)
    db.session.commit()
    flash('图片已删除', 'success')
    return redirect(url_for('admin.edit_car', car_id=car_id))


@admin_bp.route('/cars/<int:car_id>/status', methods=['POST'])
@login_required
@admin_required
def update_car_status(car_id):
    car = Car.query.get_or_404(car_id)
    new_status = request.form.get('status', 'active')
    car.status = new_status
    car.is_active = (new_status == 'active')

    if new_status == 'sold' and not car.sold_date:
        car.sold_date = datetime.utcnow()
    elif new_status != 'sold' and car.sold_date:
        car.sold_date = None

    db.session.commit()
    flash(f'车辆状态已更新为{car.status_text}', 'success')
    return redirect(url_for('admin.cars'))


@admin_bp.route('/cars/<int:car_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_car(car_id):
    car = Car.query.get_or_404(car_id)
    if car.image != 'default.jpg':
        old_path = os.path.join(current_app.config['UPLOAD_FOLDER'], car.image)
        if os.path.exists(old_path):
            os.remove(old_path)
    for img in car.images:
        old_path = os.path.join(current_app.config['UPLOAD_FOLDER'], img.filename)
        if os.path.exists(old_path):
            os.remove(old_path)
    db.session.delete(car)
    db.session.commit()
    flash('车辆已删除', 'success')
    return redirect(url_for('admin.cars'))


@admin_bp.route('/inquiries')
@login_required
@admin_required
def inquiries():
    page = request.args.get('page', 1, type=int)
    pagination = Inquiry.query.order_by(Inquiry.created_at.desc()).paginate(page=page, per_page=15, error_out=False)
    return render_template('admin/inquiries.html', pagination=pagination, inquiries=pagination.items)


@admin_bp.route('/appointments')
@login_required
@admin_required
def appointments():
    page = request.args.get('page', 1, type=int)
    status = request.args.get('status', 'all')
    query = Appointment.query
    if status != 'all':
        query = query.filter_by(status=status)
    pagination = query.order_by(Appointment.created_at.desc()).paginate(page=page, per_page=15, error_out=False)
    return render_template('admin/appointments.html', pagination=pagination, appointments=pagination.items, status=status)


@admin_bp.route('/appointments/<int:appointment_id>/status', methods=['POST'])
@login_required
@admin_required
def update_appointment_status(appointment_id):
    appointment = Appointment.query.get_or_404(appointment_id)
    new_status = request.form.get('status', 'pending')
    admin_note = request.form.get('admin_note', '').strip()
    appointment.status = new_status
    appointment.admin_note = admin_note
    db.session.commit()
    flash('预约状态已更新', 'success')
    return redirect(url_for('admin.appointments'))


@admin_bp.route('/export/cars')
@login_required
@admin_required
def export_cars():
    wb = Workbook()
    ws = wb.active
    ws.title = '车辆列表'

    headers = ['ID', '品牌', '车型', '年份', '里程(万公里)', '价格(万元)', '状态', '浏览量', '创建时间', '售出时间']
    ws.append(headers)

    for col in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col)
        cell.font = Font(bold=True, color='FFFFFF')
        cell.fill = PatternFill(start_color='4472C4', end_color='4472C4', fill_type='solid')
        cell.alignment = Alignment(horizontal='center')

    cars = Car.query.order_by(Car.id).all()
    for car in cars:
        ws.append([
            car.id,
            car.brand,
            car.model,
            car.year,
            car.mileage,
            car.price,
            car.status_text,
            car.view_count,
            car.created_at.strftime('%Y-%m-%d %H:%M') if car.created_at else '',
            car.sold_date.strftime('%Y-%m-%d %H:%M') if car.sold_date else ''
        ])

    for col in ws.columns:
        max_length = 0
        column = col[0].column_letter
        for cell in col:
            try:
                if len(str(cell.value)) > max_length:
                    max_length = len(str(cell.value))
            except:
                pass
        ws.column_dimensions[column].width = max_length + 2

    output = BytesIO()
    wb.save(output)
    output.seek(0)

    response = make_response(output.getvalue())
    response.headers['Content-Type'] = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    response.headers['Content-Disposition'] = f'attachment; filename=cars_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
    return response


@admin_bp.route('/export/inquiries')
@login_required
@admin_required
def export_inquiries():
    wb = Workbook()
    ws = wb.active
    ws.title = '咨询记录'

    headers = ['ID', '车辆', '咨询人', '联系电话', '留言', '提交时间']
    ws.append(headers)

    for col in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col)
        cell.font = Font(bold=True, color='FFFFFF')
        cell.fill = PatternFill(start_color='70AD47', end_color='70AD47', fill_type='solid')
        cell.alignment = Alignment(horizontal='center')

    inquiries = Inquiry.query.order_by(Inquiry.id).all()
    for inq in inquiries:
        ws.append([
            inq.id,
            f'{inq.car.brand} {inq.car.model}',
            inq.name,
            inq.phone,
            inq.message,
            inq.created_at.strftime('%Y-%m-%d %H:%M') if inq.created_at else ''
        ])

    for col in ws.columns:
        max_length = 0
        column = col[0].column_letter
        for cell in col:
            try:
                if len(str(cell.value)) > max_length:
                    max_length = len(str(cell.value))
            except:
                pass
        ws.column_dimensions[column].width = max_length + 2

    output = BytesIO()
    wb.save(output)
    output.seek(0)

    response = make_response(output.getvalue())
    response.headers['Content-Type'] = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    response.headers['Content-Disposition'] = f'attachment; filename=inquiries_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
    return response


@admin_bp.route('/export/appointments')
@login_required
@admin_required
def export_appointments():
    wb = Workbook()
    ws = wb.active
    ws.title = '预约记录'

    headers = ['ID', '车辆', '客户姓名', '联系电话', '预约日期', '预约时间', '留言', '状态', '创建时间']
    ws.append(headers)

    for col in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col)
        cell.font = Font(bold=True, color='FFFFFF')
        cell.fill = PatternFill(start_color='ED7D31', end_color='ED7D31', fill_type='solid')
        cell.alignment = Alignment(horizontal='center')

    appointments = Appointment.query.order_by(Appointment.id).all()
    for appt in appointments:
        ws.append([
            appt.id,
            f'{appt.car.brand} {appt.car.model}',
            appt.name,
            appt.phone,
            str(appt.appointment_date),
            appt.appointment_time,
            appt.message,
            appt.status_text,
            appt.created_at.strftime('%Y-%m-%d %H:%M') if appt.created_at else ''
        ])

    for col in ws.columns:
        max_length = 0
        column = col[0].column_letter
        for cell in col:
            try:
                if len(str(cell.value)) > max_length:
                    max_length = len(str(cell.value))
            except:
                pass
        ws.column_dimensions[column].width = max_length + 2

    output = BytesIO()
    wb.save(output)
    output.seek(0)

    response = make_response(output.getvalue())
    response.headers['Content-Type'] = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    response.headers['Content-Disposition'] = f'attachment; filename=appointments_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
    return response
