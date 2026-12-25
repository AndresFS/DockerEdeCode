from inspect import getframeinfo, currentframe
from multiprocessing import current_process

from ede.ede.validation_functions.check_bd_utils import ejecutar_sql
from ede.ede._logger import logger


def fn29B(conn, return_dict):
    """
    REGISTRO DE MATRÍCULA
    5.7 De los estudiantes en práctica
    Si la práctica se realiza durante la jornada escolar o en vacaciones existe solo un registro de matricula para el estudiante.
    Args:
        conn ([sqlalchemy.engine.Connection]): [
          Objeto que establece la conexión con la base de datos.
          Creado previamente a través de la función execute(self)
          ]
    Returns:
        [Boolean]: [
          Retorna True/False y "S/Datos" a través de logger, solo si puede:
            - No hay alumnos con formación dual
          Retorna True y “Aprobado” a través de logger, solo si se puede: 
            - Hay alumnos con formación dual y tienen su matrícula no repetida y registrada correctamente
          En todo otro caso, retorna False y "Rechazado" a través de logger.
          ]
    """
    try:
        # «Existe solo un registro de matrícula para el estudiante»: por cada estudiante DUAL con rol en una práctica se
        # cuentan sus matrículas (K12StudentEnrollment) en cualquiera de sus roles, que debe ser exactamente una. Antes la
        # unión con PersonStatus repetía filas y cada matrícula de práctica se comparaba con todos los roles, lo que con
        # más de un estudiante fallaba siempre; y exigir la matrícula en el rol de práctica duplicaría la del curso (fn2FA).
        query = ejecutar_sql(conn, """--sql
        SELECT P.PersonId,
               (SELECT count(DISTINCT K12.OrganizationPersonRoleId)
                  FROM K12StudentEnrollment K12
                  JOIN OrganizationPersonRole O2 ON O2.OrganizationPersonRoleId = K12.OrganizationPersonRoleId
                 WHERE O2.PersonId = P.PersonId AND O2.ExitDate IS NULL) as 'matriculas'
        from Person P
        where P.PersonId in (select OPR.PersonId
                               from OrganizationPersonRole OPR
                               join PersonStatus PS on PS.PersonId = OPR.PersonId
                              where OPR.RoleId = 6 --Estudiante
                                and PS.RefPersonStatusTypeId = 35 --Estudiante con formacion dual
                                and OPR.OrganizationId in (select OrganizationId
                                                             from Organization
                                                            where RefOrganizationTypeId = 47)); --Asignatura de Práctica
        """)
        if(len(query) > 0):
            repetidos = [m[0] for m in query if m[1] is not None and m[1] > 1]
            sin_matricula = [m[0] for m in query if not m[1]]
            if(len(repetidos) > 0):
                logger.error(f"Matriculas repetidas: {repetidos}")
                logger.error(f"Rechazado")
                return_dict[getframeinfo(currentframe()).function] = False
                return False
            if(len(sin_matricula) > 0):
                logger.error(f"Matricula/s no registrada/s: {sin_matricula}")
                logger.error(f"Rechazado")
                return_dict[getframeinfo(currentframe()).function] = False
                return False
            logger.info(f'Matriculas ingresadas correctamente')
            logger.info(f'Aprobado')
            return_dict[getframeinfo(currentframe()).function] = True
            return True
        else:
            logger.info(f"S/Datos")
            logger.info(f"No existen alumnos en practica registrados")
            return_dict[getframeinfo(currentframe()).function] = True
            return True
    except Exception as e:
        logger.error(f"No se pudo ejecutar la consulta: {str(e)}")
        logger.error(f"S/Datos") #Rechazado, se cambia por S/Datos por error en la consulta
        return_dict[getframeinfo(currentframe()).function] = False
        logger.info(f"{current_process().name} finalizando...")
        return False
