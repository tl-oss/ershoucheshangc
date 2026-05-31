from datetime import datetime, timedelta
from flask import Blueprint, jsonify, request
from functools import wraps
from .models import Car, Inquiry, Appointment, User, Admin, CarImage
from . import db

api_bp = Blueprint('api', __name__, url_prefix='/api')


def require_api_key(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        api_key = request.headers.get('X-API-Key')
        if not api_key or api_key != 'used-car-api-2024-secret':
            return jsonify({'error': 'Invalid or missing API key'}), 401
        return f(*args, **kwargs)
    return decorated_function


@api_bp.route('/test')
def api_test():
    return jsonify({
        'message': '二手车商城 API 运行正常',
        'version': '1.0',
        'endpoints': {
            'GET /api/cars': '获取车辆列表',
            'GET /api/cars/<id>': '获取车辆详情',
            'GET /api/inquiries': '获取咨询列表',
            'POST /api/inquiries': '创建咨询',
            'GET /api/appointments': '获取预约列表',
            'POST /api/appointments': '创建预约',
            'GET /api/stats': '获取统计数据'
        }
    })


@api_bp.route('/cars')
def api_cars_list():
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)
    brand = request.args.get('brand', '').strip()
    keyword = request.args.get('keyword', '').strip()
    status = request.args.get('status', 'active').strip()

    query = Car.query
    if status:
        query = query.filter_by(status=status)
    if brand:
        query = query.filter(Car.brand == brand)
    if keyword:
        query = query.filter(
            db.or_(
                Car.brand.contains(keyword),
                Car.model.contains(keyword),
                Car.description.contains(keyword)
            )
        )

    pagination = query.order_by(Car.created_at.desc()).paginate(page=page, per_page=per_page, error_out=False)

    return jsonify({
        'success': True,
        'data': [car.to_dict_full() for car in pagination.items],
        'pagination': {
            'page': pagination.page,
            'per_page': pagination.per_page,
            'total': pagination.total,
            'pages': pagination.pages
        }
    })


@api_bp.route('/cars/<int:car_id>')
def api_car_detail(car_id):
    car = Car.query.get_or_404(car_id)
    car.view_count += 1
    db.session.commit()

    return jsonify({
        'success': True,
        'data': car.to_dict_full()
    })


@api_bp.route('/cars/<int:car_id>/images')
def api_car_images(car_id):
    car = Car.query.get_or_404(car_id)
    images = CarImage.query.filter_by(car_id=car_id).order_by(CarImage.sort_order).all()

    return jsonify({
        'success': True,
        'data': {
            'main_image': car.image,
            'gallery': [img.to_dict() for img in images]
        }
    })


@api_bp.route('/brands')
def api_brands():
    brands = db.session.query(Car.brand).distinct().all()
    return jsonify({
        'success': True,
        'data': [b[0] for b in brands]
    })


@api_bp.route('/inquiries', methods=['GET'])
def api_inquiries_list():
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    car_id = request.args.get('car_id', type=int)

    query = Inquiry.query
    if car_id:
        query = query.filter_by(car_id=car_id)

    pagination = query.order_by(Inquiry.created_at.desc()).paginate(page=page, per_page=per_page, error_out=False)

    return jsonify({
        'success': True,
        'data': [{
            'id': i.id,
            'car_id': i.car_id,
            'car_brand': i.car.brand,
            'car_model': i.car.model,
            'name': i.name,
            'phone': i.phone,
            'message': i.message,
            'created_at': i.created_at.isoformat()
        } for i in pagination.items],
        'pagination': {
            'page': pagination.page,
            'per_page': pagination.per_page,
            'total': pagination.total,
            'pages': pagination.pages
        }
    })


@api_bp.route('/inquiries', methods=['POST'])
def api_create_inquiry():
    data = request.get_json() or {}

    required_fields = ['car_id', 'name', 'phone']
    for field in required_fields:
        if field not in data:
            return jsonify({'success': False, 'error': f'Missing required field: {field}'}), 400

    car = Car.query.get(data['car_id'])
    if not car:
        return jsonify({'success': False, 'error': 'Car not found'}), 404

    inquiry = Inquiry(
        car_id=data['car_id'],
        name=data['name'],
        phone=data['phone'],
        message=data.get('message', '')
    )
    db.session.add(inquiry)
    db.session.commit()

    return jsonify({
        'success': True,
        'message': '咨询提交成功',
        'data': {
            'id': inquiry.id,
            'name': inquiry.name,
            'phone': inquiry.phone,
            'message': inquiry.message
        }
    }), 201


@api_bp.route('/appointments', methods=['GET'])
def api_appointments_list():
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    status = request.args.get('status', '').strip()

    query = Appointment.query
    if status:
        query = query.filter_by(status=status)

    pagination = query.order_by(Appointment.created_at.desc()).paginate(page=page, per_page=per_page, error_out=False)

    return jsonify({
        'success': True,
        'data': [{
            'id': a.id,
            'car_id': a.car_id,
            'car_brand': a.car.brand,
            'car_model': a.car.model,
            'name': a.name,
            'phone': a.phone,
            'appointment_date': str(a.appointment_date),
            'appointment_time': a.appointment_time,
            'message': a.message,
            'status': a.status,
            'status_text': a.status_text,
            'created_at': a.created_at.isoformat()
        } for a in pagination.items],
        'pagination': {
            'page': pagination.page,
            'per_page': pagination.per_page,
            'total': pagination.total,
            'pages': pagination.pages
        }
    })


@api_bp.route('/appointments', methods=['POST'])
def api_create_appointment():
    data = request.get_json() or {}

    required_fields = ['car_id', 'name', 'phone', 'appointment_date', 'appointment_time']
    for field in required_fields:
        if field not in data:
            return jsonify({'success': False, 'error': f'Missing required field: {field}'}), 400

    car = Car.query.get(data['car_id'])
    if not car:
        return jsonify({'success': False, 'error': 'Car not found'}), 404

    try:
        appt_date = datetime.strptime(data['appointment_date'], '%Y-%m-%d').date()
    except ValueError:
        return jsonify({'success': False, 'error': 'Invalid date format, use YYYY-MM-DD'}), 400

    appointment = Appointment(
        car_id=data['car_id'],
        name=data['name'],
        phone=data['phone'],
        appointment_date=appt_date,
        appointment_time=data['appointment_time'],
        message=data.get('message', ''),
        status='pending'
    )
    db.session.add(appointment)
    db.session.commit()

    return jsonify({
        'success': True,
        'message': '预约提交成功',
        'data': {
            'id': appointment.id,
            'appointment_date': str(appointment.appointment_date),
            'appointment_time': appointment.appointment_time,
            'status': appointment.status
        }
    }), 201


@api_bp.route('/stats')
def api_stats():
    total_cars = Car.query.count()
    active_cars = Car.query.filter_by(status='active').count()
    sold_cars = Car.query.filter_by(status='sold').count()
    reserved_cars = Car.query.filter_by(status='reserved').count()
    total_inquiries = Inquiry.query.count()
    total_appointments = Appointment.query.count()

    popular_cars = Car.query.order_by(Car.view_count.desc()).limit(5).all()

    today = datetime.utcnow().date()
    inquiry_trend = []
    for i in range(6, -1, -1):
        day = today - timedelta(days=i)
        count = Inquiry.query.filter(
            db.func.date(Inquiry.created_at) == day
        ).count()
        inquiry_trend.append({
            'date': str(day),
            'count': count
        })

    brand_stats = db.session.query(
        Car.brand,
        db.func.count(Car.id)
    ).group_by(Car.brand).all()

    return jsonify({
        'success': True,
        'data': {
            'summary': {
                'total_cars': total_cars,
                'active_cars': active_cars,
                'sold_cars': sold_cars,
                'reserved_cars': reserved_cars,
                'total_inquiries': total_inquiries,
                'total_appointments': total_appointments,
            },
            'popular_cars': [{
                'id': c.id,
                'brand': c.brand,
                'model': c.model,
                'view_count': c.view_count,
                'price': c.price
            } for c in popular_cars],
            'inquiry_trend': inquiry_trend,
            'brand_distribution': {b[0]: b[1] for b in brand_stats}
        }
    })


@api_bp.route('/cars/popular')
def api_popular_cars():
    limit = request.args.get('limit', 10, type=int)
    cars = Car.query.filter_by(status='active').order_by(Car.view_count.desc()).limit(limit).all()

    return jsonify({
        'success': True,
        'data': [car.to_dict() for car in cars]
    })
