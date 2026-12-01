# Determinación de números primos entre 2 y 30
inicio
    funcion es_primo(n)
        si n < 2 entonces
            retornar falso
        fin_si

        divisor = 2
        mientras divisor * divisor <= n hacer
            si n % divisor == 0 entonces
                retornar falso
            fin_si
            divisor = divisor + 1
        fin_mientras
        retornar verdadero
    fin_funcion

    primos = []
    para numero en rango(2, 31) hacer
        si es_primo(numero) entonces
            primos = primos + [numero]
        fin_si
    fin_para

    imprimir("Números primos hasta 30:", primos)
    imprimir("Cantidad encontrada:", longitud(primos))
fin
