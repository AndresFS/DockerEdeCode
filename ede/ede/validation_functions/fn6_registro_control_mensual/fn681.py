from inspect import getframeinfo, currentframe
from multiprocessing import current_process
from datetime import datetime

from ede.ede.validation_functions.check_bd_utils import ejecutar_sql
from ede.ede._logger import logger


def fn681(conn, return_dict):
    """
    REGISTRO CONTROL MENSUAL DE ASISTENCIA O CONTROL DE SUBVENCIONES
    6.2 Contenido mínimo, letra c.8
    Los estudiantes de formación dual se encuentran identificados en el sistema.
    Args:
        conn ([sqlalchemy.engine.Connection]): [
          Objeto que establece la conexión con la base de datos.
          Creado previamente a través de la función execute(self)
          ]
    Returns:
        [Boolean]: [
          Retorna True/False y "S/Datos" a través de logger, solo si puede:
            - A
          Retorna True y “Aprobado” a través de logger, solo si se puede: 
            - A
          En todo otro caso, retorna False y "Rechazado" a través de logger.
          ]
    """
    arr = []
    arr2 = []
    arr3 = []
    dias_laborales = []
    dias_laborales2 = []
    numero = 0
    try:

        _S1 = """SELECT OrganizationId
                FROM Organization
                WHERE RefOrganizationTypeId = 47;"""

        _S2 = """SELECT Parent_OrganizationId
                FROM OrganizationRelationship
                WHERE OrganizationId = ?;"""

        _S3 = """SELECT OrganizationId
                FROM K12Course
                WHERE OrganizationId = ? and RefWorkbasedLearningOpportunityTypeId=1 ;"""

        _S4 = """SELECT personid 
              from OrganizationPersonRole
              where OrganizationId=? and RoleId = 6 ;"""

        _S5 = """SELECT b.Identifier
              from PersonStatus a 
              join personidentifier b 
              on  a.personid = b.personId  
              where a.RefPersonStatusTypeId=35 and a.personid=? """

        # Se revisan todas las prácticas, no solo la primera. Una práctica cuyo curso no es de formación DUAL
        # (K12Course sin aprendizaje en la empresa) es una práctica profesional: no es el caso de esta regla y se
        # salta, en vez de rechazar con «La asignatura no esta enlazada para que sea de partica profesional».
        _q1 = ejecutar_sql(conn, _S1)
        duales = 0
        for q1 in _q1:
            for q2 in ejecutar_sql(conn, _S2, str(q1[0])):
                for q3 in ejecutar_sql(conn, _S3, str(q2[0])):
                    duales += 1
                    _q4 = ejecutar_sql(conn, _S4, str(q3[0]))
                    if(len(_q4) == 0):
                        logger.error(f"No tiene alumnos en la asignatura ")
                        logger.error(f"Rechazado")
                        return_dict[getframeinfo(currentframe()).function] = False
                        logger.info(f"{current_process().name} finalizando...")
                        return False
                    for q4 in _q4:
                        if(len(ejecutar_sql(conn, _S5, str(q4[0]))) == 0):
                            arr.append(str(q4[0]))
        if(len(arr) != 0):
            logger.error(f"Los siguientes alumnos no tienen identificador de Formacion Dual : {str(sorted(set(arr)))} ")
            logger.error(f"Rechazado")
            return_dict[getframeinfo(currentframe()).function] = False
            logger.info(f"{current_process().name} finalizando...")
            return False
        if duales == 0:
            logger.info(f"En el colegio no hay asignaturas de práctica de formación DUAL.")
        logger.info(f"Aprobado")
        return_dict[getframeinfo(currentframe()).function] = True
        logger.info(f"{current_process().name} finalizando...")
        return True

    except Exception as e:
        logger.error(
            f"NO se pudo ejecutar la consulta de entrega de informaciÓn: {str(e)}")
        logger.error(f"Rechazado")
        return_dict[getframeinfo(currentframe()).function] = False
        logger.info(f"{current_process().name} finalizando...")
        return False
