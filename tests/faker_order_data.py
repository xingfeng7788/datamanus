# -*- coding: UTF-8 -*-
import pymysql
import random
from faker import Faker
from datetime import datetime, timedelta

# --- 配置区域 ---
db_config = {
    'host': '127.0.0.1',
    'user': 'root',
    'password': '123456',
    'charset': 'utf8mb4',
    'port': 13306,
    'cursorclass': pymysql.cursors.DictCursor
}
DB_NAME = "order_db"
fake = Faker(['zh_CN'])

# 真实地理映射
CHINA_GEO = {
    "广东省": {"广州市": ["天河区", "越秀区", "海珠区"], "深圳市": ["南山区", "福田区", "宝安区"]},
    "浙江省": {"杭州市": ["西湖区", "滨江区", "上城区"], "宁波市": ["海曙区", "鄞州区"]},
    "上海市": {"上海市": ["浦东新区", "徐汇区", "静安区", "黄浦区"]},
    "北京市": {"北京市": ["朝阳区", "海淀区", "西城区", "东城区"]},
    "四川省": {"成都市": ["武侯区", "锦江区", "青羊区"], "绵阳市": ["涪城区"]},
    "江苏省": {"南京市": ["鼓楼区", "玄武区"], "苏州市": ["姑苏区", "工业园区"]}
}


def get_conn(use_db=True):
    config = db_config.copy()
    if use_db: config['database'] = DB_NAME
    return pymysql.connect(**config)


def get_real_product_name(category):
    data = {
        '数码': (['华为', '小米', '苹果'], ['手机', '耳机', '平板'], ['Pro', 'Max', '旗舰版']),
        '家电': (['美的', '海尔', '戴森'], ['洗衣机', '吸尘器', '空气炸锅'], ['智能型', '经典款']),
        '美妆': (['雅诗兰黛', '兰蔻', '欧莱雅'], ['精华', '口红', '面霜'], ['限量版', '紧致型']),
        '服饰': (['耐克', '优衣库', '李宁'], ['运动鞋', '卫衣', '夹克'], ['秋冬款', '联名款']),
        '生鲜': (['智利', '泰国', '五常'], ['车厘子', '榴莲', '大米'], ['特级', '冷链版'])
    }
    brands, items, suffixes = data.get(category, (['通用'], ['商品'], ['标准']))
    return f"{random.choice(brands)}{random.choice(items)}({random.choice(suffixes)})"


def init_database():
    """初始化数据库及所有带 COMMENT 的表结构"""
    conn = get_conn(use_db=False)
    with conn.cursor() as cursor:
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {DB_NAME} DEFAULT CHARACTER SET utf8mb4")
    conn.close()

    conn = get_conn(use_db=True)
    with conn.cursor() as cursor:
        cursor.execute("SET FOREIGN_KEY_CHECKS = 0")
        for t in ["logistics", "order_items", "orders", "product_listings", "products", "promotions", "shops",
                  "platforms", "users"]:
            cursor.execute(f"DROP TABLE IF EXISTS {t}")

        ddls = [
            "CREATE TABLE users (user_id INT AUTO_INCREMENT PRIMARY KEY COMMENT '用户唯一ID', username VARCHAR(50) NOT NULL COMMENT '姓名', phone VARCHAR(20) NOT NULL COMMENT '手机号', age INT COMMENT '年龄', province VARCHAR(50) COMMENT '省份', city VARCHAR(50) COMMENT '城市', district VARCHAR(50) COMMENT '区县', registration_date DATETIME COMMENT '注册日期') ENGINE=InnoDB COMMENT='消费者基础表'",
            "CREATE TABLE platforms (platform_id INT AUTO_INCREMENT PRIMARY KEY COMMENT '平台ID', platform_name VARCHAR(50) NOT NULL COMMENT '平台名称', platform_type VARCHAR(20) COMMENT '类型') ENGINE=InnoDB COMMENT='流量渠道表'",
            "CREATE TABLE shops (shop_id INT AUTO_INCREMENT PRIMARY KEY COMMENT '店铺ID', shop_name VARCHAR(100) NOT NULL COMMENT '店铺全称', biz_category VARCHAR(20) COMMENT '主营类目') ENGINE=InnoDB COMMENT='商家档案表'",
            "CREATE TABLE promotions (promo_id INT AUTO_INCREMENT PRIMARY KEY COMMENT '促销ID', promo_name VARCHAR(100) COMMENT '名称', discount_value DECIMAL(10, 2) COMMENT '面额') ENGINE=InnoDB COMMENT='营销活动表'",
            "CREATE TABLE products (product_id INT AUTO_INCREMENT PRIMARY KEY COMMENT '商品ID', shop_id INT, product_name VARCHAR(200) NOT NULL COMMENT '商品名称', category VARCHAR(20) COMMENT '大类', price DECIMAL(10, 2) NOT NULL COMMENT '零售价', cost_price DECIMAL(10, 2) COMMENT '成本价', FOREIGN KEY (shop_id) REFERENCES shops (shop_id)) ENGINE=InnoDB COMMENT='商品明细表'",
            "CREATE TABLE product_listings (listing_id INT AUTO_INCREMENT PRIMARY KEY COMMENT '上架ID', product_id INT, platform_id INT, listing_status VARCHAR(20) COMMENT '状态:在售,缺货,已下架', update_time DATETIME, FOREIGN KEY (product_id) REFERENCES products(product_id), FOREIGN KEY (platform_id) REFERENCES platforms(platform_id)) ENGINE=InnoDB COMMENT='产品上架状态表'",
            "CREATE TABLE orders (order_id VARCHAR(50) PRIMARY KEY COMMENT '订单号', user_id INT, platform_id INT, promo_id INT, total_amount DECIMAL(10, 2) NOT NULL COMMENT '总金额', discount_amount DECIMAL(10, 2) DEFAULT 0.00 COMMENT '折扣金额', source_medium VARCHAR(50) COMMENT '归因媒介', order_status VARCHAR(20) COMMENT '订单状态', created_at DATETIME COMMENT '下单时间') ENGINE=InnoDB COMMENT='订单交易表'",
            "CREATE TABLE order_items (item_id INT AUTO_INCREMENT PRIMARY KEY, order_id VARCHAR(50), product_id INT, quantity INT NOT NULL, unit_price DECIMAL(10, 2) NOT NULL, FOREIGN KEY (order_id) REFERENCES orders(order_id) ON DELETE CASCADE) ENGINE=InnoDB COMMENT='订单行明细表'",
            "CREATE TABLE logistics (logistics_id INT AUTO_INCREMENT PRIMARY KEY COMMENT '物流唯一ID', order_id VARCHAR(50) COMMENT '关联订单号', tracking_no VARCHAR(100) COMMENT '快递单号', carrier VARCHAR(50) COMMENT '快递公司', logistics_status VARCHAR(20) COMMENT '状态:待揽收,已揽收,运输中,派送中,已签收,异常拒收', shipped_at DATETIME COMMENT '发货时间', delivered_at DATETIME COMMENT '签收时间', FOREIGN KEY (order_id) REFERENCES orders(order_id) ON DELETE CASCADE) ENGINE=InnoDB COMMENT='物流信息表'"
        ]
        for sql in ddls: cursor.execute(sql)
        cursor.execute("SET FOREIGN_KEY_CHECKS = 1")
    conn.commit()
    conn.close()


def seed_data(num_orders=100000, num_users=5000):
    conn = get_conn()
    cursor = conn.cursor()
    try:
        # 1. 基础维度
        plats = [('天猫旗舰店', '综合'), ('京东自营', '自营'), ('抖音商城', '直播'), ('微信小程序', '私域'),
                 ('线下门店', '门店')]
        cursor.executemany("INSERT INTO platforms (platform_name, platform_type) VALUES (%s, %s)", plats)

        promos = [('满300-50', 50.00), ('拉新券', 20.00), ('节日红包', 10.00), ('无活动', 0.00)]
        cursor.executemany("INSERT INTO promotions (promo_name, discount_value) VALUES (%s, %s)", promos)

        # 2. 用户 (10年跨度)
        users_data = []
        for _ in range(num_users):
            prov = random.choice(list(CHINA_GEO.keys()))
            city = random.choice(list(CHINA_GEO[prov].keys()))
            dist = random.choice(CHINA_GEO[prov][city])
            users_data.append((fake.name(), fake.phone_number(), random.randint(18, 70), prov, city, dist,
                               fake.date_time_between(start_date='-10y', end_date='now')))
        cursor.executemany(
            "INSERT INTO users (username, phone, age, province, city, district, registration_date) VALUES (%s,%s,%s,%s,%s,%s,%s)",
            users_data)
        cursor.execute("SELECT user_id, registration_date FROM users");
        user_records = cursor.fetchall()

        # 3. 店铺与产品 (重点：填充 product_listings)
        categories = ['数码', '家电', '美妆', '服饰', '生鲜']
        product_pool, listings_batch = [], []
        for _ in range(40):
            cat = random.choice(categories)
            s_name = f"{fake.company()[:4]}{cat}旗舰店"  # 无空格
            cursor.execute("INSERT INTO shops (shop_name, biz_category) VALUES (%s, %s)", (s_name, cat))
            s_id = cursor.lastrowid
            for _ in range(random.randint(8, 15)):
                price = round(random.uniform(100, 5000), 2)
                cursor.execute(
                    "INSERT INTO products (shop_id, product_name, category, price, cost_price) VALUES (%s,%s,%s,%s,%s)",
                    (s_id, get_real_product_name(cat), cat, price, price * 0.6))
                p_id = cursor.lastrowid
                product_pool.append({'id': p_id, 'price': price})
                # 上架到 2-4 个平台
                for plat_id in random.sample([1, 2, 3, 4, 5], random.randint(2, 4)):
                    listings_batch.append((p_id, plat_id, random.choice(['在售', '缺货', '已下架']), datetime.now()))
        cursor.executemany(
            "INSERT INTO product_listings (product_id, platform_id, listing_status, update_time) VALUES (%s,%s,%s,%s)",
            listings_batch)

        # 4. 订单与高级物流逻辑
        order_st = ['待付款', '已付款', '待发货', '已发货', '已签收', '退款中', '已关闭']
        weights = [0.03, 0.05, 0.05, 0.1, 0.7, 0.04, 0.03]
        carriers = ['顺丰速运', '中通快递', '韵达快递', '京东物流']

        o_batch, i_batch, l_batch = [], [], []
        for i in range(num_orders):
            user = random.choice(user_records)
            order_date = fake.date_time_between(start_date=user['registration_date'], end_date='now')
            order_sn = f"ORD{order_date.strftime('%y%m%d%H%M%S%f')}{i}"
            prod = random.choice(product_pool)
            status = random.choices(order_st, weights=weights)[0]
            promo = random.randint(1, 4)
            dist_val = 20.0 if promo != 4 else 0.0

            o_batch.append(
                (order_sn, user['user_id'], random.randint(1, 5), promo, (prod['price'] - dist_val), dist_val,
                 random.choice(['朋友圈', '关键词搜索', '抖音推荐']), status, order_date))
            i_batch.append((order_sn, prod['id'], 1, prod['price']))

            # 物流状态逻辑映射
            if status in ['待发货', '已发货', '已签收', '退款中']:
                l_status = '待揽收'
                ship_t, deli_t = None, None
                if status in ['已发货', '已签收']:
                    l_status = random.choice(['运输中', '派送中']) if status == '已发货' else '已签收'
                    ship_t = order_date + timedelta(hours=random.randint(6, 48))
                    if l_status == '已签收':
                        deli_t = ship_t + timedelta(days=random.randint(1, 4))
                elif status == '退款中':
                    l_status = '异常拒收'

                l_batch.append((order_sn, fake.ean13(), random.choice(carriers), l_status, ship_t, deli_t))

            if len(o_batch) >= 2000:
                cursor.executemany("INSERT INTO orders VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)", o_batch)
                cursor.executemany(
                    "INSERT INTO order_items (order_id, product_id, quantity, unit_price) VALUES (%s,%s,%s,%s)",
                    i_batch)
                if l_batch: cursor.executemany(
                    "INSERT INTO logistics (order_id, tracking_no, carrier, logistics_status, shipped_at, delivered_at) VALUES (%s,%s,%s,%s,%s,%s)",
                    l_batch)
                o_batch, i_batch, l_batch = [], [], []

        if o_batch:
            cursor.executemany("INSERT INTO orders VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)", o_batch)
            cursor.executemany(
                "INSERT INTO order_items (order_id, product_id, quantity, unit_price) VALUES (%s,%s,%s,%s)", i_batch)
            if l_batch: cursor.executemany(
                "INSERT INTO logistics (order_id, tracking_no, carrier, logistics_status, shipped_at, delivered_at) VALUES (%s,%s,%s,%s,%s,%s)",
                l_batch)

        conn.commit()
        print(f"✅ 10万数据填充完毕。product_listings 已激活，物流状态已细化。")
    except Exception as e:
        conn.rollback();
        print(f"❌ 失败: {e}")
    finally:
        conn.close()


if __name__ == "__main__":
    init_database()
    seed_data(500000)