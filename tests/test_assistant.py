from security.assistant import parse_smart_command

def test_assistant():
    # Cari ekleme testi
    res1 = parse_smart_command("Yeni cari Ahmet Şirketi")
    assert res1["action"] == "create_cari"
    print("Cari parse passed.")

    # Satış faturası testi
    res2 = parse_smart_command("Ahmet Müşterisine 5 adet ekmek satışı 100 TL")
    assert res2["action"] == "create_fatura"
    assert res2["miktar"] == "5"
    print("Fatura parse passed.")

if __name__ == "__main__":
    test_assistant()
