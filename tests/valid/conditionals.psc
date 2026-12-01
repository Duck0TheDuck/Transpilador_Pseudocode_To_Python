inicio
    edad = 20
    tiene_licencia = verdadero
    suspendido = falso

    si edad >= 18 y tiene_licencia y no suspendido entonces
        imprimir("Puede conducir")
        si edad >= 21 o tiene_licencia == verdadero entonces
            imprimir("Aprobado categoria completa")
        fin_si
    sino_si edad >= 18 y no tiene_licencia entonces
        imprimir("Necesita tramitar licencia")
    sino
        imprimir("Menor de edad")
    fin_si
fin
