# Programa válido complejo que ejercita funciones, alcances, control anidado y expresiones
inicio
    umbral_global = 10

    funcion evaluar_numero(n, bono)
        resultado = 0
        si n > umbral_global y no (bono == 0) entonces
            resultado = (n * 2) + bono
        sino_si n == umbral_global o n == 5 entonces
            resultado = n + bono
        sino
            resultado = n - 1
        fin_si
        retornar resultado
    fin_funcion

    valores = [3, 5, 10, 12]
    total = 0

    para item en valores hacer
        parcial = evaluar_numero(item, 4)
        mientras parcial > 20 hacer
            parcial = parcial - 5
        fin_mientras
        total = total + parcial
    fin_para

    imprimir("Total procesado:", total)
fin
