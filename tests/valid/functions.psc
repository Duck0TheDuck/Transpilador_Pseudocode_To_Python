inicio
    factor_global = 2

    funcion cuadrado(x)
        retornar x * x
    fin_funcion

    funcion calcular(a, b)
        suma_local = cuadrado(a) + b
        retornar suma_local * factor_global
    fin_funcion

    funcion saludar(nombre)
        imprimir("Hola", nombre)
    fin_funcion

    saludar("Equipo")
    total = calcular(3, 4)
    imprimir("Total:", total)
fin
