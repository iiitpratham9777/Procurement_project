from app.core.security import create_access_token, decode_token, hash_password, verify_password


def test_password_roundtrip():
    h = hash_password("hunter2")
    assert verify_password("hunter2", h)
    assert not verify_password("wrong", h)


def test_jwt_roundtrip():
    import uuid
    uid = uuid.uuid4()
    oid = uuid.uuid4()
    t = create_access_token(user_id=uid, organization_id=oid, role="EMPLOYEE")
    claims = decode_token(t)
    assert claims["sub"] == str(uid)
    assert claims["org"] == str(oid)
    assert claims["role"] == "EMPLOYEE"
