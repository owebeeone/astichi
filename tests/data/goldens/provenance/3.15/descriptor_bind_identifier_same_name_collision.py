astichi_hole(__astichi_root__Pipeline__)

@astichi_insert(__astichi_root__Pipeline__, ref=Pipeline)
def __astichi_root__Pipeline__():
    astichi_keep(shared)
    astichi_keep(shared__astichi_scoped_1)
    result = []
    astichi_hole(cells)

    @astichi_insert(cells, ref=Pipeline.Root.CellA)
    def __astichi_contrib__Root__cells__0__CellA():
        astichi_keep(shared)
        shared = 10
        astichi_export(shared)

    @astichi_insert(cells, ref=Pipeline.Root.CellB)
    def __astichi_contrib__Root__cells__1__CellB():
        astichi_keep(shared__astichi_scoped_1)
        shared__astichi_scoped_1 = 20
        astichi_export(shared__astichi_scoped_1)
    astichi_hole(consumers)

    @astichi_insert(consumers, ref=Pipeline.Root.ConsumerA)
    def __astichi_contrib__Pipeline__consumers__0__ConsumerA():
        astichi_keep(shared)
        astichi_pass(result, outer_bind=True).append(('a', shared))

    @astichi_insert(consumers, ref=Pipeline.Root.ConsumerB)
    def __astichi_contrib__Pipeline__consumers__1__ConsumerB():
        astichi_keep(shared__astichi_scoped_1)
        astichi_pass(result, outer_bind=True).append(('b', shared__astichi_scoped_1))
    final = tuple(result)
# astichi-provenance: eNrtWUFvG0UUdmOvYzuJK0gDtBVSoWlkVAhEgBCNBEpSuASsqiD1VK3W3nFm15ud1c66SRBICInAYS6IgZ/BH+DAASTOnDly5wDiwAne7M56d+2xvXbjkAOW4mRm3nsz7833vnkz+VT7pn69EH5Y0aABZ+X3idlzEP+aN5un/D7/hDdYqUXME/6QN3CBld459nwx+rkc1B4ZTg9xMbRnOE6o2Pwi1uz03HY41jQOs0YXLJOzZZjTamNLxwTmZMV2cBxKv0cME6RfEKLsCT2Won5b71hC8s4BcUzRftlEtO1bXkB8vWW5pm6ZyA2sjoV8ncKcuiu+2sRxLGoRd9M74bTFyo7lIpfw/QVWgzGddDoUBXy/wGoIbCSjddFMSyzhG/i5XouVDP+AQkzwWt8lfJVd0/tr9QkJdP2e5SFhTdc5vo6fDR0SFmgLP7+/gG/uF/A6/L4V2zVYpYtOjohvhsaVMiN6C2zpXYh2AF7eRR2IXqMZfYJ4M0QoOL6NN0C2CuvvHUKoqEJyySOUuM5J7OPGQwDGI8OHNm+yWvcoNciWuke6iTpGzwnCttY9iuQqqV5YX1kAqBrjBq/gywlQ8Go2jn1cdBHylJFblzFI/N8Y3IwyxYaPzHzqBt6U8R62rI53PlfwvRlX/0y0+gRQtE08aG/Ny58CK+9Qah242RReDGA3UTCM9bKPKOyuWE6BaR9AAqI4ZZUIL8cLWwkz3AK2yZAMipCiTpNqdrFsOTjxRFofCgjz5uNt0bXhOYvSWhGsLY/aIq2NHIdytfaK1H4yux9pw6v9/VD1bg1kJX6dNRI0tIkb+FZL1++HPBOuRNdf0fU9+GsHUha/Mai/HWUyfquJ34ZfO/Cz18R3p01ONaKHgz8YLvwgHwP2gZuX+EhqqVQ16Uc5QVnZIy4NDDcDTLyyX2OlLhwtfZgNgBGfPh7+WD3eVHTsET/g4+FYnyK+Qu+y1FsbDcSnlECUvYjVTdQmviGOWEekLejn8cZyKZrozeoob77NpRd5U2CL8tTMUEpRnEOs6MNpGO5vdScQOdMLUIbiYOyvTCvjTiU+wvM5AoUBTMJZSeRlPhV74RKUX5pM3FzRGugVcVCHhy36KOj5LgXwnjbZUkibHpzkh7K+OCvm2YqYZ/dCMo/9XzCPnZt5fkyTzRX885x4Bv8yI7HYcyIW/OtYJsG/nQN1/J4o/oH/HKKC0cSA/8mf3HYRvqblgt2z5gK7CrYFDdg1+GNk9s9eNJWktdK4oqkK/EHh5uGrCqeSLJxKCUpiWKWNP913XdWroK/XFPSVXM36K4oKKNk69yKqGG5EVKpvT3XID+kluThsMrvr2xN3PZsCeS5tnkEpn62mxsfjq+mRuctqBM716A2AD3DqlxGlCjs3pJ31TDDWsr2DCXQrnZtlw/OQa07w78WUf5DPH/a87JsK/kxgJb1IdsngyTo3pZ0taSdPofeq1Hkzplel1EtS6s5o1h6LlFlYW5Wlgztvf6zkSIXqHIhbMcs44h4lzqop8sgVhYHeCHsqnxXknRFjV7MPBeHLSfj4RcHpB1/xMyDHrYQcdy8kOdoXlhzt7yZWAGdOifb3Ys75UaH9w0SfUjRo/yQAPI7/Wnn5z/6f/y46/+2eN//Zf0N3A9t9oht3N2Nax3INhw/f0DRpUwObWnJDG1P1aEF4tg+7K0xVpKmVKXJb6NWl3pUsSNMm19KXwvSy12bHaa7L9O0pLtNDIJ0ExNx3b2NEtwInGbEYJ8mRiORjMrx8wxN29M+KzX8BeKHNlA==
