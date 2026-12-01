# Estadísticas sobre una lista de calificaciones
inicio
    funcion calcular_estadisticas(lista)
        suma = 0
        maximo = lista[0]

        para valor en lista hacer
            suma = suma + valor
            si valor > maximo entonces
                maximo = valor
            fin_si
        fin_para

        promedio = suma / longitud(lista)
        imprimir("Suma:", suma)
        imprimir("Promedio:", promedio)
        imprimir("Máximo:", maximo)
    fin_funcion

    calificaciones = [85, 92, 78, 96, 88]
    calcular_estadisticas(calificaciones)
fin
