from models import User


def test_password_hashing():
    u = User(username='alice')
    assert not u.check_password('x')
    u.set_password('secret')
    assert u.check_password('secret')
    assert not u.check_password('wrong')
