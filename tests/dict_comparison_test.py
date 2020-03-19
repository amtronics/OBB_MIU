import random
import string
import pytest

import cohi.HUMS.protobuf_util as pb

def random_string(length):
    if length < 0:
        raise Exception
    return "".join(random.choice(string.ascii_lowercase) for i in range(length))


@pytest.fixture
def random_dict_func():
    def func():
        keys = random.randint(0,100)
        max_length = 20
        
        d = {}
        while len(d) < keys:
            key_length = random.randint(0, max_length)
            key = random_string(key_length)
            value = random.randint(0, 100)
            d[key] = value
        return d
    return func

@pytest.fixture
def random_nested_dict_func(random_dict_func):
    def func():
        max_nested = 3

        d = random_dict_func()

        keys = random.sample(d.keys(), random.randint(0, min(max_nested, len(d))))

        for key in keys:
            # Replace with new dictionary
            d[key] = random_dict_func()

        return d

    return func

@pytest.fixture
def random_dict(random_dict_func, request):
    return random_dict_func()

@pytest.fixture
def two_random_dicts(random_dict_func, request):
    return random_dict_func(),random_dict_func()

def test_both_empty():
    ret = pb.compare_dicts({}, {})
    assert ret == {}

def test_base_is_none(random_dict):
    ret = pb.compare_dicts(None, random_dict)
    assert ret == random_dict

def test_new_is_none(random_dict):
    ret = pb.compare_dicts(random_dict, None)
    assert ret == random_dict

def test_new_is_empty(random_dict):
    ret = pb.compare_dicts(random_dict, {})
    assert ret == random_dict

def test_base_is_empty(random_dict):
    ret = pb.compare_dicts(random_dict, {})
    assert ret == random_dict

@pytest.mark.repeat(20)
def test_correct_diff(two_random_dicts):
    d1, d2 = two_random_dicts

    ret = pb.compare_dicts(d1, d2)

    # Calculate diff
    # Start with copy of d2
    d3 = dict(d2)
    # Remove keys from d3 where the key is in d1 and d2 and value is the same
    for (k,v) in d2.items():
        if k in d1 and d1[k] == d2[k]:
            d3.pop(k, None)


    assert ret == d3

@pytest.mark.repeat(20)
def test_nested_dict_comparison(random_nested_dict_func):
    d1 = random_nested_dict_func()
    d2 = random_nested_dict_func()

    ret = pb.compare_dicts(d1, d2)

    # Calculate diff
    # Start with copy of d2
    d3 = dict(d2)
    # Remove keys from d3 where the key is in d1 and d2 and value is the same
    for (k,v) in d2.items():
        if k in d1:
            # If both values are dicts, then remove again
            v1 = d1[k]
            v2 = d2[k]
            if v1 == v2:
                d3.pop(k, None)
            elif isinstance(v1, dict) and isinstance(v2, dict):
                sub = dict(v2)
                for (subkey,subvalue) in v2.items():
                    if subkey in v1:
                        # If both values are dicts, then remove again
                        if v1[subkey] == v2[subkey]:
                            sub.pop(subkey, None)
                d3[k] = sub
            else:
                d3[k] = v2
             


    assert ret == d3