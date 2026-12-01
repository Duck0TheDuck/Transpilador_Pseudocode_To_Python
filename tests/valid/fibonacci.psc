inicio
    funcion fibonacci(n)
        si n <= 1 entonces
            retornar n
        fin_si
        retornar fibonacci(n - 1) + fibonacci(n - 2)
    fin_funcion

    i = 0
    mientras i < 7 hacer
        imprimir(fibonacci(i))
        i = i + 1
    fin_mientras
fin
