astichi_hole(__astichi_root__Pipeline__)

@astichi_insert(__astichi_root__Pipeline__, ref=Pipeline)
def __astichi_root__Pipeline__():
    events = []
    astichi_hole(body)

    @astichi_insert(body, ref=Pipeline.Root.Loop)
    def __astichi_contrib__Root__body__0__Loop():
        astichi_import(events, outer_bind=True)
        astichi_hole(slot__iter_0)

        @astichi_insert(slot__iter_0, ref=Pipeline.Root.Loop.Step0[0])
        def __astichi_contrib__Pipeline__slot__iter_0__0__Step0():
            astichi_import(__astichi_assign__inst__Pipeline__ref__Root__name__events, bound=True)
            __astichi_assign__inst__Pipeline__ref__Root__name__events.append('first')
        astichi_hole(slot__iter_1)

        @astichi_insert(slot__iter_1, order=1, ref=Pipeline.Root.Loop.Step1[1])
        def __astichi_contrib__Pipeline__slot__iter_1__0__Step1():
            astichi_import(events, outer_bind=True)
            events.append('second')
        astichi_hole(slot__iter_2)

        @astichi_insert(slot__iter_2, order=2, ref=Pipeline.Root.Loop.Step2[2])
        def __astichi_contrib__Pipeline__slot__iter_2__0__Step2():
            events = astichi_pass(events, outer_bind=True)
            events.append('third')
    result = events
    astichi_keep(__astichi_assign__inst__Pipeline__ref__Root__name__events)
    astichi_export(__astichi_assign__inst__Pipeline__ref__Root__name__events)
    __astichi_assign__inst__Pipeline__ref__Root__name__events = events
# astichi-provenance: eNrtWc1v40QUTxsn/Ug/KKhZUXZRWSDb1bKlLUIIIS2quiCklgi259XIiScdJ67Hsp1+HJC4AHuYA9IagTjwJ/AfcOPcv4HrcuXIhTf2OLGdcTpJu1UORKoSj9978z5+83vTmW9LP/1xuxB+WFH3/ICVv6RG18LB86Be/z54EnwTbDCtQY3z4GmwQQpM++zMcfnb78TL0oludXHAX+3plhUq1n+INVtduxm+q+vHaaPTphGwBZjTbBITEQpzsmLTPwulD6hugPR9LspWUCzluU3UMrnk2hG1DP78ftd2qWUhy/Sxq1ubznngNVjZMm1s02B/ms03qYVoq+VhP9gvsHlsG6j/dok/JiUqZJ281W0wTXePPIiZrPZcJq+zNdTzxaXUR+gr08HcGkIBeYPcCR3mFrwGubs/Td7eL5B34Pvd2K7OZjv4/JS6RmhcKpMzWmCVzyGbvkntx7gF2dmoRx8/TrbNc0wekBrIzoH/3WNs+55EsuJQj9rWeRxj7SkU/kR34Tmos/nOaeIlq3ROkYFbetfyw+dS5zSSm02Mgn/lCCDlXc8zj+w0DmZ8UMH+YELL+CT0EZJXYKVDn7o4rrs0jWWRRrIYwsQEyKaQiiN35LWYS2eULfjnDobqH/M8BfWcvM/FUIc5l/sxkddSkZC1wTmLwloRrC0Ia7VMBkhZrrco9FbigDdDuCRNvtqDi2x0O1N08iGr9dHbpLbvmg2EnoQw5gscoS2EDih1AA/ko6z2JxFMyKM6+RS+duFvr04e9yuvlia2FHtgHjvU9S9ZNUt5Wftarrcs9FaTWSuwGbHmUlgpchSzedoF4kAN0zaCEFSze9T2fN1OAYssPmNah8vEKLkrZqql1uyt9KieCeeedIHfuzLQNLCmgTUNrL2SkzK24Fm81Jwn0VYgN7IijKymUZe0X+3FIBuVoO4DCer6tJl0KkTgoY+drZcJQfJsPMyxj/uB6CHHgd8AlWQ0Lm7FS4qTMUJ9elNF6/P+lD+zUoN2I2D+msQi+S1LVtUBVFUH4VeVwq96Kfygm+z6vHCwVFK8DpKpzF4M58Byr7eCNeg4uuNgHt1QpcVEOZJJYKWW6QL9R7ngGktCYzWfMqtSyhSjmC0ZuEldHboQbBHANugrUZntYSmVyVbIAJX9rqQnAUcR0BZx1txht+E1XdPxs+X5S/kpFdpsDGlJUFMic1PgXEEE9YJpHPXq0lGfUZQuCU5QEWclzzKbOI0VeBmiRGZeqWiZ0WhpyarEZlzsd13bg0aB6qwS7jAc2Fkdi/2ezPoNEv/2JBL/do/4tyeR+EfabCRXKPkln7hvdP+Qv9JlsUkom7wgf49J02UPOJWz/ABPV/N5+paUp8UoJv8MJWby73hM3H40VSiok/FGplXD/hK72VYNVBPGrb6Qkkbbs9yjxfY8fF0DrbfXpAFKSbd9ZwTZdXXZiMy31ci8XeOGZfm8PibHOSVuv8eTDiTefgg/JoG7dyaRu3d63L0zHnd/kUjagYx5D5VOA4bs03qHTA5s2y85GlgdsQdUhd7tcXrAfaH8MEXrb6ZH9YyHm0IYZf8F2JzoNlDyieka17lbf1ld4M8rdIH2jyFhpylr+v8WIGkBO2O3gOnJagHjAFF2YKd6MpjRG6QcAZmrYkLmYx4m5LLryrKZ0Yj1ZMFKSiKzN6ypsLKLPTi2DgZ7iyZMaenechlTaoKeudpykp6T9pZH2jD0m1YHY0ftbmEQQRdqdxKCetWvIkY968VnCme9Nx7F0J3HxfCdR0UdHbKpUc5lwzhcopTDByPkUMYlCnyhnHg9Z1iytmUpEtc2cP4Kl0XR3dPmf0zdTg0=
