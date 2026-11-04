astichi_hole(__astichi_root__Root__)

@astichi_insert(__astichi_root__Root__, ref=Root)
def __astichi_root__Root__():
    trace = []
    astichi_hole(body)

    @astichi_insert(body, ref=Root.Pipeline)
    def __astichi_contrib__Root__body__0__Pipeline():
        astichi_hole(__astichi_root__Middle__)

        @astichi_insert(__astichi_root__Middle__, ref=Root.Pipeline.Middle)
        def __astichi_root__Middle__():
            astichi_hole(head)

            @astichi_insert(head, ref=Root.Pipeline.Middle.Head)
            def __astichi_contrib__Middle__head__0__Head():
                astichi_hole(__astichi_root__Root__)

                @astichi_insert(__astichi_root__Root__, ref=Root.Pipeline.Middle.Head.Root)
                def __astichi_root__Root__():
                    astichi_hole(body)

                    @astichi_insert(body, ref=Root.Pipeline.Middle.Head.Root.First)
                    def __astichi_contrib__Root__body__0__First():
                        leaf_tag = 'leaf-a'
                        astichi_pass(trace, bound=True).append(leaf_tag)

                    @astichi_insert(body, order=1, ref=Root.Pipeline.Middle.Head.Root.Second)
                    def __astichi_contrib__Root__body__1__Second():
                        leaf_tag = 'leaf-b'
                        astichi_pass(trace, bound=True).append(leaf_tag)
            astichi_hole(tail)

            @astichi_insert(tail, ref=Root.Pipeline.Middle.Tail)
            def __astichi_contrib__Middle__tail__0__Tail():
                astichi_hole(__astichi_root__Root__)

                @astichi_insert(__astichi_root__Root__, ref=Root.Pipeline.Middle.Tail.Root)
                def __astichi_root__Root__():
                    astichi_hole(body)

                    @astichi_insert(body, ref=Root.Pipeline.Middle.Tail.Root.First)
                    def __astichi_contrib__Root__body__0__First():
                        leaf_tag = 'leaf-a'
                        astichi_pass(trace, bound=True).append(leaf_tag)

                    @astichi_insert(body, order=1, ref=Root.Pipeline.Middle.Tail.Root.Second)
                    def __astichi_contrib__Root__body__1__Second():
                        leaf_tag = 'leaf-b'
                        astichi_pass(trace, bound=True).append(leaf_tag)
    result = trace
# astichi-provenance: eNrtWltv40QUTptL06QJagMIdsUK2KVkWbWwIMQDAlR1d1Upuxa0+8DLynLiSceOa0e202wkkHjh8jDaBxh+Bj+lP4N3xC/gjC+J7YxzdZqwm0htlPE5xzPnfOc7Z0bzU/bPvw9SzoekJcumJPfEkDsaon9QQfiFntIfaZVk6obco89oFadI5uHztsme/uw9zF5KWgdR9uhY0jRHUfjV12x29IbzTJAuwkY3FZmSHXin0sCKiA14J0k37OeO9GNDkkH6LhMlu6IvZZkNsakwyVvnhiaz3x9btnSOZLHeUWDANqUGOmz3qFUnOU3RkW7Q2iYpNAxNNJpNC9m0liIFpMvi4GmZ/QxKFPC7+L1OnWQk89yCdeM3+tPGb5M3xf58TMOwRfHU+U/xTfyOM2GmbdXx+7VNfLuWwnfg+wPfpkTyLdTrGqbsGObKxIymSPEReNNWDP0BaoJ3qoL7sX1n68zH+B7eB9ltmHvnAum2xZEstg3L0LWev779ZxD4S8mE31QghVY38JAUW11RRk2po9nO72yr68rlA6Mwv5wLkNyRZSnnehgHWzaoIHvYmVknYsx3KZI9sw0T+WHnejHreRGXHJQogNgQUJE7G34o8mGHkh2710YQ+AvmJirEuH3bRzq887XBknAltBB8Y/idac9aGqzteNb2Iw7AOb5eydPb9Rd86KAlaHKvjxbe6P1IzPHn5KMBcBuGbptK3ccuy29R/EQUv1XaiCUGQAJ/EbXwpYsU/LWAv4GvI/g7FvCDQfBnd1XQ8XsxriJvRRPviSLLGhqbenthH/LexR8d9iF+sUTHxGGIZDACuuQrlzzl3eScQKocIPmxYFNxoHTizGkFYTQbfycJoqsVBBGPiBaFnw/HE9EjxQRun8lPJwHfPI4GP68hqSlCy8DCfRbvpnyw0OSPDR3aDD1UbHAJOgwwdiBRkmkputyvIEXPRsXzgBgtLZWxpQXq95HNHNOxUaiSjoz9oJ1qS5ZFZ6xI342uSKFESJEtr50J1eE0axBItm50wC24pG5tpFIBx/2m7rCByIQqQ7Wswl4TGeq3ZuAeaFqkdhvp8pil3ohZqpqGafBVb3qqt+Pr7x1u/fVGESnLqGGYErQ00GoClkF/ROTKfuQU3UKmTWfjtrgk5pGYejcYFPVgg20BTGgsIV6vO48GmEtiIFKyWL5Ptkr1Uza1/KA1mVwp51alaVQyJ/G1lKegIi6GYu1nPWabKL6RUTcdeAElWyayO6ZuAQmJAik6nW0bGvoLzjZjysoeZOb7ongGsNbl5KnZT8aJSDnKKB4V12mfWZIh4mEUx+eweiuWTZLkXE7eqofszQugWRfhn41d1zIIVv0KbI8kVfXhpKk5F5FWeUyahZKITE7tq22EIDpRD8UL+akb8oUz9ZT8puLpxFvTievTiU/JzTmf22YjZxQDEvXSCbgoqF0XslyxBQP6aq7OIEG4vYLomryOrwRU/loSVF4GZCQd6gUfP5KMLSkavb4zyFFHR2wqzub/qTOn1Ts6moZE12dE863/39XaYKhFRgPrzcV6c3G9m4t1698/mHnKr1QJNf+qtbQSP8x+6g9sMqtFgL+vCXBNgKtxuqJecSOyPlqZZ4uTTi/waEX9Z3Z2XR+rrJG14scqvM3vEFt/vzmh6nJOVjgTGQWOWPHWdOJ8cExwxjBcVkdEmyO2YGJ4cT3EsJJp//9KzLgreHNm5fXkXNJZMfr2TM5EFlz45NydyXimMmAqN7g7M64NZ2rbnlo5uI8I2isnmbCFOBTcm+z+7mgUTJuOI2/8SjHDY5Km4N9Ace+3wl1cuFXr3tE9/A9MQ7G/
