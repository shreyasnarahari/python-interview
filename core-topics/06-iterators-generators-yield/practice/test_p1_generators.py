from p1_generators import generate_primes

def test_generate_primes():
    primes = list(generate_primes(20))
    assert primes == [2, 3, 5, 7, 11, 13, 17, 19]

if __name__ == "__main__":
    test_generate_primes()
    print("06 generators tests passed!")
