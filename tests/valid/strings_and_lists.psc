inicio
    saludo = "Hola" + " " + "Python"
    imprimir(saludo)

    numeros = [10, 20, 30]
    numeros[1] = 25

    imprimir("Longitud:", longitud(numeros))
    imprimir("Elemento 1:", numeros[1])

    acumulado = 0
    para n en numeros hacer
        acumulado = acumulado + n
    fin_para
    imprimir("Suma:", acumulado)
fin
