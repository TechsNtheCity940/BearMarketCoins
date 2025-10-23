from utils.image import guess_coin_type_by_size


def test_guess_coin_type():
    assert guess_coin_type_by_size(10)[0] == 'dime'
    assert guess_coin_type_by_size(20)[0] == 'penny'
    assert guess_coin_type_by_size(30)[0] == 'nickel'
    assert guess_coin_type_by_size(40)[0] == 'quarter'
    assert guess_coin_type_by_size(55)[0] == 'half'
    assert guess_coin_type_by_size(80)[0] == 'dollar'
