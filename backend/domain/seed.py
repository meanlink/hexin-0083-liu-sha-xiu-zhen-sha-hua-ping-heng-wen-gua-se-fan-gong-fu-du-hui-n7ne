from domain.demo import samples


def seed(conn):
    with conn.cursor() as cursor:
        cursor.executemany("INSERT INTO art_racks(code,shelf_label,keeper_only) VALUES (%s,%s,%s) ON CONFLICT DO NOTHING",
                           [("RACK-TOP","窗侧展示阶",False),("RACK-KEEP","有色层风险待管理员阶",True)])
        cursor.executemany(
            "INSERT INTO sand_bottles(code,title,home_rack,current_rack,packing) "
            "VALUES (%s,%s,'RACK-TOP','RACK-TOP',%s) ON CONFLICT DO NOTHING",
            [("BOTTLE-ORCH","赭石横纹瓶","compact"),("BOTTLE-SEA","海青横纹瓶","loose")],
        )
        cursor.executemany("INSERT INTO sand_layers(bottle_code,layer_no,shade,thickness_mm) "
                           "VALUES (%s,%s,%s,%s) ON CONFLICT DO NOTHING",
                           [(code,1,"本白底层",3.4) for code in ("BOTTLE-ORCH","BOTTLE-SEA")]+
                           [("BOTTLE-ORCH",2,"赭石表层",3.2),("BOTTLE-SEA",2,"海青表层",2.8)])
        cursor.executemany("INSERT INTO scratch_examples(reference,strength,repeats,span_mm,packing,reveal_mm) "
                           "VALUES (%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING",samples())
