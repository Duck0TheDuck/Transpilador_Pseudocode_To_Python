inicio
    funcion factorial(n)
        si n <= 1 entonces
            retornar 1
        sino
            retornar n * factorial(n - 1)
        fin_si
    fin_funcion

    resultado = factorial(5)
    imprimir("Factorial de 5:", resultado)
fin
