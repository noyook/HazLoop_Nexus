CATEGORIES = [
    {"name": "证件类", "order": 1, "items": [
        {"check_item": "行驶证", "order": 1}, {"check_item": "营运证", "order": 2},
        {"check_item": "保险", "order": 3}, {"check_item": "驾驶证", "order": 4},
        {"check_item": "从业资格证有效期", "order": 5}, {"check_item": "年检", "order": 6},
        {"check_item": "交强险", "order": 7}, {"check_item": "环保标志", "order": 8},
    ]},
    {"name": "车辆外观与安全设备", "order": 2, "items": [
        {"check_item": "车身损坏/变形/锈蚀", "order": 1}, {"check_item": "安全标识牌", "order": 2},
        {"check_item": "灭火器/灭火毯", "order": 3}, {"check_item": "静电接地线", "order": 4},
    ]},
    {"name": "发动机舱内部", "order": 3, "items": [
        {"check_item": "蓄电池", "order": 1}, {"check_item": "冷却液", "order": 2},
        {"check_item": "机油燃油", "order": 3}, {"check_item": "风扇皮带", "order": 4},
        {"check_item": "转向液", "order": 5}, {"check_item": "制动液", "order": 6},
    ]},
    {"name": "车辆外观检查", "order": 4, "items": [
        {"check_item": "风窗玻璃", "order": 1}, {"check_item": "后视镜", "order": 2},
        {"check_item": "轮胎胎压", "order": 3}, {"check_item": "刮水器", "order": 4},
        {"check_item": "灯光反射器", "order": 5}, {"check_item": "号牌", "order": 6},
        {"check_item": "危险标识牌", "order": 7}, {"check_item": "侧后防护", "order": 8},
        {"check_item": "反光标识", "order": 9}, {"check_item": "导静电拖线", "order": 10},
        {"check_item": "保险杠", "order": 11}, {"check_item": "火花熄灭器", "order": 12},
        {"check_item": "灭火器", "order": 13}, {"check_item": "危险警告标志牌", "order": 14},
    ]},
    {"name": "发动机启动后", "order": 5, "items": [
        {"check_item": "运转平稳无异响", "order": 1}, {"check_item": "仪表报警装置", "order": 2},
        {"check_item": "洗涤器刮水器", "order": 3}, {"check_item": "气压制动气压", "order": 4},
    ]},
    {"name": "驾驶室内部", "order": 6, "items": [
        {"check_item": "安全带", "order": 1}, {"check_item": "内后视镜", "order": 2},
        {"check_item": "转向盘自由行程（≤15°）", "order": 3}, {"check_item": "踏板自由行程", "order": 4},
        {"check_item": "变速器", "order": 5}, {"check_item": "驻车制动", "order": 6},
        {"check_item": "卫星定位终端", "order": 7}, {"check_item": "防护用品", "order": 8},
    ]},
    {"name": "罐体与厢体检查", "order": 7, "items": [
        {"check_item": "罐体涂层/标志", "order": 1}, {"check_item": "紧急切断阀（闭止状态）", "order": 2},
        {"check_item": "安全附件", "order": 3}, {"check_item": "装卸附件", "order": 4},
        {"check_item": "紧固件", "order": 5}, {"check_item": "检验证书有效期", "order": 6},
    ]},
    {"name": "货物装载与固定", "order": 8, "items": [
        {"check_item": "货物装载固定情况，防移动/泄漏", "order": 1},
    ]},
]


async def seed_categories(db):
    if await db.categories.count_documents({}) == 0:
        await db.categories.insert_many(CATEGORIES)
        print(f"Seeded {len(CATEGORIES)} categories")
