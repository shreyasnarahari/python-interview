from p1_testing import parse_user_role

def test_parse_user_role_valid():
    assert parse_user_role("ADMIN") == "admin"
    assert parse_user_role(" User ") == "user"
    assert parse_user_role("guest") == "guest"

def test_parse_user_role_invalid():
    failed = False
    try:
        parse_user_role("superuser")
    except ValueError:
        failed = True
    assert failed is True

if __name__ == "__main__":
    test_parse_user_role_valid()
    test_parse_user_role_invalid()
    print("15 testing tests passed!")
