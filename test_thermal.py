from thermal import junction_temp


def test_junction_temp():
    # 25 C + 5 W * 8 C/W = 25 + 40 = 65 C
    assert junction_temp(5, 8, 25) == 65


# Lets you run this file directly with: python3 test_thermal.py
if __name__ == "__main__":
    test_junction_temp()
    print("test_junction_temp passed")
