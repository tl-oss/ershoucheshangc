import os
import sys
import random
from datetime import datetime, timedelta
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app, db
from app.models import Admin, Car, Inquiry, User, Favorite, Appointment, Review, CarImage
from werkzeug.security import generate_password_hash


def create_placeholder_image(filepath, brand, model, color, suffix=''):
    width, height = 640, 420
    img = Image.new('RGB', (width, height), color)
    draw = ImageDraw.Draw(img)

    draw.rectangle([20, 20, width - 20, height - 20], outline='white', width=3)
    draw.rectangle([25, 25, width - 25, height - 25], outline='white', width=1)

    try:
        font_large = ImageFont.truetype("msyh.ttc", 36)
        font_small = ImageFont.truetype("msyh.ttc", 22)
    except Exception:
        font_large = ImageFont.load_default()
        font_small = ImageFont.load_default()

    text1 = f"{brand} {model}"
    if suffix:
        text1 = f"{text1} - {suffix}"
    bbox1 = draw.textbbox((0, 0), text1, font=font_large)
    x1 = (width - (bbox1[2] - bbox1[0])) // 2
    draw.text((x1, height // 2 - 50), text1, fill='white', font=font_large)

    text2 = "二手车商城演示图片"
    bbox2 = draw.textbbox((0, 0), text2, font=font_small)
    x2 = (width - (bbox2[2] - bbox2[0])) // 2
    draw.text((x2, height // 2 + 10), text2, fill='#cccccc', font=font_small)

    draw.ellipse([width // 2 - 60, height - 90, width // 2 - 40, height - 70], fill='white')
    draw.ellipse([width // 2 - 10, height - 90, width // 2 + 10, height - 70], fill='white')
    draw.ellipse([width // 2 + 40, height - 90, width // 2 + 60, height - 70], fill='white')

    img.save(filepath, 'JPEG', quality=85)


DEMO_CARS = [
    {
        'brand': '宝马', 'model': '3系 325Li', 'year': 2022, 'mileage': 2.8,
        'price': 22.8, 'color': '#2c5f8a',
        'description': '宝马3系325Li，2022年上牌，行驶2.8万公里，车况极佳。配备2.0T发动机，8AT变速箱，动力充沛。全车原版原漆，无事故无泡水，定期4S店保养。配置丰富：哈曼卡顿音响、全景天窗、LED大灯、自动泊车等。'
    },
    {
        'brand': '奔驰', 'model': 'C级 C260L', 'year': 2021, 'mileage': 3.5,
        'price': 24.5, 'color': '#3a3a3a',
        'description': '奔驰C260L运动版，2021年上牌，行驶3.5万公里。1.5T+48V轻混系统，油耗经济。内饰豪华，柏林之声音响，64色氛围灯，双联屏设计。全程4S保养记录，支持检测。'
    },
    {
        'brand': '奥迪', 'model': 'A4L 40TFSI', 'year': 2022, 'mileage': 2.1,
        'price': 21.5, 'color': '#5a5a5a',
        'description': '奥迪A4L 40TFSI时尚动感型，2022年上牌，2.1万公里。2.0T发动机，7速双离合，驾驶感受流畅。虚拟座舱仪表盘，MMI触控系统，B&O音响。原版原漆，车况精品。'
    },
    {
        'brand': '丰田', 'model': '凯美瑞 2.5G', 'year': 2023, 'mileage': 1.2,
        'price': 16.8, 'color': '#1a5c3a',
        'description': '丰田凯美瑞2.5G豪华版，2023年上牌，仅1.2万公里，准新车状态。2.5L自然吸气发动机，平顺可靠。TSS智行安全系统，车道偏离预警，自适应巡航。省油耐用，家用首选。'
    },
    {
        'brand': '本田', 'model': '雅阁 260TURBO', 'year': 2022, 'mileage': 2.5,
        'price': 15.6, 'color': '#8a2c2c',
        'description': '本田雅阁260TURBO旗舰版，2022年上牌，2.5万公里。1.5T高功率发动机，CVT无级变速，操控灵活。Honda SENSING安全超感系统，HUD抬头显示，无线充电。空间宽敞，性价比高。'
    },
    {
        'brand': '大众', 'model': '迈腾 380TSI', 'year': 2021, 'mileage': 4.2,
        'price': 16.2, 'color': '#4a4a6a',
        'description': '大众迈腾380TSI豪华版，2021年上牌，4.2万公里。2.0T高功率发动机，7速湿式双离合，动力强劲。全景天窗，电动尾门，丹拿音响。德系品质，商务家用两相宜。'
    },
    {
        'brand': '特斯拉', 'model': 'Model 3 标准续航', 'year': 2023, 'mileage': 0.8,
        'price': 20.9, 'color': '#2a2a3a',
        'description': '特斯拉Model 3标准续航版，2023年上牌，仅0.8万公里，几乎全新。续航556km，百公里加速6.1秒。AP辅助驾驶，OTA远程升级，15英寸触控大屏。新能源指标，免购置税。'
    },
    {
        'brand': '宝马', 'model': '5系 530Li', 'year': 2020, 'mileage': 5.6,
        'price': 32.8, 'color': '#1a3a5a',
        'description': '宝马530Li领先型，2020年上牌，5.6万公里。2.0T高功率发动机，采埃孚8AT，驾驶质感出色。豪华座椅，四区空调，宝华韦健音响可选。商务旗舰，气场十足。'
    },
    {
        'brand': '比亚迪', 'model': '汉EV 尊贵型', 'year': 2023, 'mileage': 1.5,
        'price': 18.9, 'color': '#3a1a5a',
        'description': '比亚迪汉EV尊贵型，2023年上牌，1.5万公里。刀片电池，续航715km，快充0.5小时80%。DiPilot智能驾驶辅助，DiLink车机系统，5G连接。国产新能源标杆，配置越级。'
    },
    {
        'brand': '奔驰', 'model': 'GLC 260L', 'year': 2021, 'mileage': 3.8,
        'price': 29.8, 'color': '#5a3a1a',
        'description': '奔驰GLC260L动感型，2021年上牌，3.8万公里。2.0T+9AT，4MATIC四驱系统，通过性出色。全景天窗，电动尾门，柏林之声音响。SUV销量王者，家庭出行首选。'
    },
    {
        'brand': '丰田', 'model': 'RAV4 2.5L 双擎', 'year': 2022, 'mileage': 2.0,
        'price': 19.5, 'color': '#2a5a2a',
        'description': '丰田RAV4荣放双擎四驱版，2022年上牌，2.0万公里。2.5L混动系统，百公里油耗5L，E-CVT平顺。E-Four电子四驱，TSS安全系统。省油省心，越野城市兼顾。'
    },
    {
        'brand': '保时捷', 'model': 'Macan 2.0T', 'year': 2020, 'mileage': 4.5,
        'price': 42.8, 'color': '#6a2a2a',
        'description': '保时捷Macan 2.0T，2020年上牌，4.5万公里。2.0T发动机，7速PDK双离合，操控精准。全景天窗，BOSE音响，运动排气。豪华品牌入门之选，驾驶乐趣与品质兼备。'
    },
]

CAR_STATUSES = ['active', 'active', 'active', 'active', 'active', 'active', 'active', 'active', 'reserved', 'sold']

GALLERY_SUFFIXES = ['外观', '内饰', '发动机', '后备箱']


def seed():
    app = create_app()
    with app.app_context():
        db_path = app.config['SQLALCHEMY_DATABASE_URI'].replace('sqlite:///', '')
        if os.path.exists(db_path):
            os.remove(db_path)
            print('✓ 已删除旧数据库')

        db.create_all()

        if Admin.query.count() == 0:
            admin = Admin(username='admin', password=generate_password_hash('admin123'))
            db.session.add(admin)
            db.session.commit()
            print('✓ 管理员账号已创建 (用户名: admin, 密码: admin123)')

        if User.query.count() == 0:
            sample_users = [
                {'username': 'zhangsan', 'password': '123456', 'phone': '13800138001'},
                {'username': 'lisi', 'password': '123456', 'phone': '13900139002'},
                {'username': 'wangwu', 'password': '123456', 'phone': '13700137003'},
            ]
            user_objects = []
            for u in sample_users:
                user = User(username=u['username'], password=generate_password_hash(u['password']), phone=u['phone'])
                db.session.add(user)
                user_objects.append(user)
            db.session.commit()
            print(f'✓ 已插入 {len(sample_users)} 个演示用户账号 (密码均为 123456)')

        if Car.query.count() == 0:
            upload_dir = app.config['UPLOAD_FOLDER']
            os.makedirs(upload_dir, exist_ok=True)

            for idx, car_data in enumerate(DEMO_CARS):
                color = car_data.pop('color')
                image_filename = f"car_{car_data['brand']}_{car_data['model'].replace(' ', '_')}.jpg"
                image_path = os.path.join(upload_dir, image_filename)

                create_placeholder_image(image_path, car_data['brand'], car_data['model'], color)

                status = random.choice(CAR_STATUSES)
                view_count = random.randint(50, 500)
                
                car = Car(
                    **car_data, 
                    image=image_filename, 
                    is_active=(status == 'active'),
                    status=status,
                    view_count=view_count
                )
                
                if status == 'sold':
                    car.sold_date = datetime.now() - timedelta(days=random.randint(1, 30))
                
                db.session.add(car)
                db.session.flush()

                gallery_count = random.randint(1, 3)
                for i in range(gallery_count):
                    suffix = GALLERY_SUFFIXES[i]
                    gallery_filename = f"car_{car.id}_{i+1}_{car_data['brand']}_{suffix}.jpg"
                    gallery_path = os.path.join(upload_dir, gallery_filename)
                    create_placeholder_image(gallery_path, car_data['brand'], car_data['model'], color, suffix)
                    
                    car_img = CarImage(car_id=car.id, filename=gallery_filename, sort_order=i)
                    db.session.add(car_img)

            db.session.commit()
            print(f'✓ 已插入 {len(DEMO_CARS)} 辆演示车辆数据（含多图片画廊、浏览量和状态）')

        users = User.query.all()
        cars = Car.query.all()

        if Favorite.query.count() == 0:
            for i, user in enumerate(users):
                for j in range(1 + i, 4 + i):
                    if j < len(cars):
                        fav = Favorite(user_id=user.id, car_id=cars[j].id)
                        db.session.add(fav)
            db.session.commit()
            print('✓ 已插入演示收藏数据')

        if Inquiry.query.count() == 0:
            today = datetime.now()
            for day_offset in range(7):
                date = today - timedelta(days=day_offset)
                inquiry_count = random.randint(1, 4)
                for i in range(inquiry_count):
                    car = random.choice(cars)
                    user = random.choice(users + [None])
                    inq = Inquiry(
                        car_id=car.id,
                        user_id=user.id if user else None,
                        name=random.choice(['张先生', '李女士', '王先生', '赵女士', '陈先生', '刘女士']),
                        phone=f'13{random.randint(5, 9)}{random.randint(10000000, 99999999)}',
                        message=random.choice([
                            '请问这辆车还在吗？', '能优惠多少？', '支持分期付款吗？', 
                            '什么时候可以看车？', '有检测报告吗？', '能试驾吗？'
                        ]),
                        type='inquiry',
                        created_at=date
                    )
                    db.session.add(inq)
            db.session.commit()
            print(f'✓ 已插入 {Inquiry.query.count()} 条演示咨询数据（7天趋势）')

        if Appointment.query.count() == 0:
            today = datetime.now().date()
            for day_offset in range(7):
                date = today - timedelta(days=day_offset)
                appt_count = random.randint(0, 3)
                for i in range(appt_count):
                    car = random.choice([c for c in cars if c.status == 'active'])
                    user = random.choice(users + [None])
                    status = random.choice(['pending', 'confirmed', 'completed'])
                    appt = Appointment(
                        car_id=car.id,
                        user_id=user.id if user else None,
                        name=random.choice(['张先生', '李女士', '王先生', '赵女士']),
                        phone=f'13{random.randint(5, 9)}{random.randint(10000000, 99999999)}',
                        appointment_date=date + timedelta(days=random.randint(1, 7)),
                        appointment_time=random.choice(['09:00', '10:00', '14:00', '15:00', '16:00']),
                        message=random.choice(['想试驾', '带家人看车', '详细了解配置', '']),
                        status=status,
                        admin_note='已安排接待' if status != 'pending' else '',
                        created_at=datetime.combine(date, datetime.min.time())
                    )
                    db.session.add(appt)
            db.session.commit()
            print(f'✓ 已插入 {Appointment.query.count()} 条演示预约数据（7天趋势）')

        if Review.query.count() == 0:
            sold_cars = [c for c in cars if c.status == 'sold']
            for car in sold_cars[:min(3, len(sold_cars))]:
                for i in range(random.randint(1, 3)):
                    user = random.choice(users)
                    rev = Review(
                        car_id=car.id,
                        user_id=user.id,
                        rating=random.randint(4, 5),
                        car_rating=random.randint(4, 5),
                        service_rating=random.randint(3, 5),
                        content=random.choice([
                            '非常满意！车况很好，和描述一致，销售顾问也很专业，耐心解答了所有问题。已经入手了，推荐大家来看看！',
                            '整体不错，车辆保养得很好，价格也合理。服务态度很好，五星好评。',
                            '太棒了！车子确实名不虚传，省油省心。商家服务周到，检测报告齐全，买得放心！',
                            '车是好车，开着很稳，内饰也很新。售后服务也不错，有问必答。'
                        ])
                    )
                    db.session.add(rev)
            db.session.commit()
            print(f'✓ 已插入 {Review.query.count()} 条演示评价数据')

        print('\n演示数据初始化完成！')


if __name__ == '__main__':
    seed()
