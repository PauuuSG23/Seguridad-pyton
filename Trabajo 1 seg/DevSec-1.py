from dataclasses import dataclass, asdict
from typing import Dict, Optional, List
import json, os, tempfile, unicodedata, re

DATA_FILE = "vehiculos2.json"

# Variables de cifrado César
CIFRADO_HABILITADO = True  # Cambiar a False para desactivar el cifrado
DESPLAZAMIENTO_CESAR = 3   # Número de posiciones a desplazar en el cifrado

@dataclass
class Vehiculo:
    placa: str
    marca: str
    modelo: str
    tipo: str
    color: str
    estado: str

vehiculos: Dict[str, Vehiculo] = {}

# ----- Funciones de Cifrado César -----
def cifrar_cesar(texto: str, desplazamiento: int = DESPLAZAMIENTO_CESAR) -> str:
    """Cifra un texto usando el algoritmo de Cifrado César"""
    if not CIFRADO_HABILITADO:
        return texto
    
    resultado = []
    for char in texto:
        if char.isalpha():
            ascii_base = ord('A') if char.isupper() else ord('a')
            cifrado = chr((ord(char) - ascii_base + desplazamiento) % 26 + ascii_base)
            resultado.append(cifrado)
        elif char.isdigit():
            # También ciframos números
            cifrado = chr((ord(char) - ord('0') + desplazamiento) % 10 + ord('0'))
            resultado.append(cifrado)
        else:
            resultado.append(char)
    return ''.join(resultado)

def descifrar_cesar(texto: str, desplazamiento: int = DESPLAZAMIENTO_CESAR) -> str:
    """Descifra un texto cifrado con Cifrado César"""
    if not CIFRADO_HABILITADO:
        return texto
    
    return cifrar_cesar(texto, -desplazamiento)

# ----- Persistencia con Cifrado -----
def _atomic_write_json(path: str, data: dict):
    dirpath = os.path.dirname(os.path.abspath(path)) or "."
    fd, tmp_path = tempfile.mkstemp(prefix=".tmp_", dir=dirpath, text=True)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            # Ciframos los datos antes de guardarlos
            if CIFRADO_HABILITADO:
                datos_cifrados = {}
                for clave, valor in data.items():
                    clave_cifrada = cifrar_cesar(clave)
                    valor_cifrado = {k: cifrar_cesar(str(v)) for k, v in valor.items()}
                    datos_cifrados[clave_cifrada] = valor_cifrado
                json.dump(datos_cifrados, f, ensure_ascii=False, indent=2)
            else:
                json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp_path, path)
    finally:
        if os.path.exists(tmp_path):
            try: 
                os.remove(tmp_path)
            except: 
                pass

def guardar():
    data = {placa: asdict(v) for placa, v in vehiculos.items()}
    _atomic_write_json(DATA_FILE, data)

def cargar():
    if not os.path.exists(DATA_FILE):
        return
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            raw = json.load(f)
        vehiculos.clear()
        for placa_cifrada, v_cifrado in raw.items():
            try:
                # Desciframos los datos
                if CIFRADO_HABILITADO:
                    placa = descifrar_cesar(placa_cifrada)
                    v_descifrado = {k: descifrar_cesar(str(v)) for k, v in v_cifrado.items()}
                else:
                    placa = placa_cifrada
                    v_descifrado = v_cifrado
                
                vehiculos[placa] = Vehiculo(
                    placa=str(v_descifrado["placa"]),
                    marca=str(v_descifrado["marca"]),
                    modelo=str(v_descifrado["modelo"]),
                    tipo=str(v_descifrado["tipo"]),
                    color=str(v_descifrado["color"]),
                    estado=str(v_descifrado["estado"]),
                )
            except Exception as e:
                print(f"⚠ Error al procesar el vehículo {placa_cifrada}: {e}")
                continue
    except json.JSONDecodeError:
        print(f"⚠ El archivo {DATA_FILE} está dañado o vacío. Se ignorará.")
    except Exception as e:
        print(f"⚠ No se pudo cargar {DATA_FILE}: {e}")

# ----- Entrada segura -----
def leer_entero(mensaje: str, minimo: Optional[int] = None, maximo: Optional[int] = None) -> int:
    while True:
        try:
            dato = input(mensaje).strip()
            valor = int(dato)
            if minimo is not None and valor < minimo:
                print(f"⚠ Debe ser >= {minimo}."); continue
            if maximo is not None and valor > maximo:
                print(f"⚠ Debe ser <= {maximo}."); continue
            return valor
        except ValueError:
            print("⚠ Entrada inválida: ingrese un número entero.")
        except EOFError:
            print("\n🛈 Entrada terminada por el usuario (EOF).")
            raise KeyboardInterrupt

def leer_texto(mensaje: str, minimo_len: int = 1, maximo_len: int = 60, regex: Optional[str] = None) -> str:
    while True:
        try:
            txt = input(mensaje).strip()
            if len(txt) < minimo_len:
                print(f"⚠ El texto no puede estar vacío (mínimo {minimo_len})."); continue
            if len(txt) > maximo_len:
                print(f"⚠ Máximo {maximo_len} caracteres."); continue
            if regex and not re.match(regex, txt):
                print(f"⚠ Formato inválido. Debe cumplir con el patrón: {regex}"); continue
            return txt
        except EOFError:
            print("\n🛈 Entrada terminada por el usuario (EOF).")
            raise KeyboardInterrupt

def leer_opcion(mensaje: str, opciones: List[str]) -> str:
    while True:
        try:
            print(mensaje)
            for i, opcion in enumerate(opciones, 1):
                print(f"{i}) {opcion}")
            seleccion = leer_entero(f"Seleccione una opción (1-{len(opciones)}): ", 1, len(opciones))
            return opciones[seleccion - 1]
        except KeyboardInterrupt:
            raise

# ----- Validadores especiales -----
def _normalizar_sn(txt: str) -> str:
    txt = txt.strip().lower()
    txt = unicodedata.normalize("NFKD", txt)
    return "".join(ch for ch in txt if not unicodedata.combining(ch))

def leer_sn(mensaje: str) -> bool:
    opciones_si = {"s", "si", "y", "yes", "sí"}
    opciones_no = {"n", "no"}
    while True:
        try:
            r = input(mensaje)
        except EOFError:
            print("\n🛈 Entrada terminada por el usuario (EOF).")
            raise KeyboardInterrupt
        r_norm = _normalizar_sn(r)
        if r_norm in opciones_si:
            return True
        if r_norm in opciones_no:
            return False
        print("⚠ Respuesta inválida. Escriba 's' (sí) o 'n' (no).")

def confirmar(mensaje: str = "¿Confirmar? (s/n): ") -> bool:
    return leer_sn(mensaje)

# ----- Operaciones CRUD -----
def crear_vehiculo():
    print("\n== Crear Vehículo ==")
    
    # Validar formato de placa (ejemplo: ABC123 o ABC-123)
    placa = leer_texto("Placa (formato: ABC123 o ABC-123): ", regex=r'^[A-Za-z]{3}[-]?[0-9]{3}$')
    placa = placa.upper()
    
    if placa in vehiculos:
        print("⚠ Ya existe un vehículo con esa placa."); return
    
    marca = leer_texto("Marca: ")
    modelo = leer_texto("Modelo: ")
    
    tipos = ["Sedán", "SUV", "Pickup", "Hatchback", "Deportivo", "Camión", "Motocicleta"]
    tipo = leer_opcion("Tipo de vehículo:", tipos)
    
    color = leer_texto("Color: ")
    
    estados = ["Activo", "Inactivo", "En Mantenimiento", "En Reparación", "Vendido"]
    estado = leer_opcion("Estado del vehículo:", estados)
    
    vehiculos[placa] = Vehiculo(placa, marca, modelo, tipo, color, estado)
    guardar()
    print("✅ Vehículo creado y guardado.")
    if CIFRADO_HABILITADO:
        print("🔒 Datos cifrados con Cifrado César")

def listar_vehiculos():
    print("\n== Listar Vehículos ==")
    if not vehiculos:
        print("No hay vehículos registrados."); return
    
    print(f"{'Placa':<10} | {'Marca':<15} | {'Modelo':<15} | {'Tipo':<12} | {'Color':<10} | {'Estado':<15}")
    print("-" * 85)
    for v in vehiculos.values():
        print(f"{v.placa:<10} | {v.marca:<15} | {v.modelo:<15} | {v.tipo:<12} | {v.color:<10} | {v.estado:<15}")

def buscar_vehiculo():
    print("\n== Buscar Vehículo ==")
    print("1) Buscar por placa")
    print("2) Buscar por marca")
    print("3) Buscar por tipo")
    
    try:
        opcion = leer_entero("Seleccione opción de búsqueda: ", 1, 3)
        
        if opcion == 1:
            placa = leer_texto("Placa a buscar: ", regex=r'^[A-Za-z]{3}[-]?[0-9]{3}$').upper()
            v = vehiculos.get(placa)
            if v:
                print("✅ Encontrado:")
                print(f"   Placa: {v.placa}")
                print(f"   Marca: {v.marca}")
                print(f"   Modelo: {v.modelo}")
                print(f"   Tipo: {v.tipo}")
                print(f"   Color: {v.color}")
                print(f"   Estado: {v.estado}")
            else:
                print("⚠ No existe un vehículo con esa placa.")
        
        elif opcion == 2:
            marca = leer_texto("Marca a buscar: ")
            encontrados = [v for v in vehiculos.values() if marca.lower() in v.marca.lower()]
            if encontrados:
                print(f"\n✅ Se encontraron {len(encontrados)} vehículos:")
                for v in encontrados:
                    print(f"   {v.placa}: {v.marca} {v.modelo} ({v.estado})")
            else:
                print("⚠ No se encontraron vehículos de esa marca.")
        
        elif opcion == 3:
            tipos = list(set([v.tipo for v in vehiculos.values()]))
            if not tipos:
                print("⚠ No hay vehículos registrados."); return
                
            tipo = leer_opcion("Seleccione tipo:", tipos)
            encontrados = [v for v in vehiculos.values() if v.tipo == tipo]
            
            if encontrados:
                print(f"\n✅ Se encontraron {len(encontrados)} vehículos tipo {tipo}:")
                for v in encontrados:
                    print(f"   {v.placa}: {v.marca} {v.modelo} ({v.color}, {v.estado})")
            else:
                print(f"⚠ No se encontraron vehículos tipo {tipo}.")
                
    except KeyboardInterrupt:
        print("\nBúsqueda cancelada.")

def leer_texto_opcional(mensaje: str, actual: str, minimo_len: int = 1, maximo_len: int = 60) -> str:
    while True:
        try:
            txt = input(f"{mensaje} [{actual}]: ").strip()
            if txt == "":
                return actual
            if len(txt) < minimo_len:
                print(f"⚠ El texto no puede estar vacío (mínimo {minimo_len})."); continue
            if len(txt) > maximo_len:
                print(f"⚠ Máximo {maximo_len} caracteres."); continue
            return txt
        except EOFError:
            print("\n🛈 Entrada terminada por el usuario (EOF).")
            raise KeyboardInterrupt

def actualizar_vehiculo():
    print("\n== Actualizar Vehículo ==")
    placa = leer_texto("Placa del vehículo a actualizar: ", regex=r'^[A-Za-z]{3}[-]?[0-9]{3}$').upper()
    
    if placa not in vehiculos:
        print("⚠ No existe un vehículo con esa placa."); return

    v = vehiculos[placa]
    print("📝 Deje el campo en blanco y presione Enter para mantener el valor actual.")
    
    print(f"\nVehículo actual: {v.marca} {v.modelo} ({v.placa})")
    
    nueva_marca = leer_texto_opcional("Nueva marca", v.marca)
    nuevo_modelo = leer_texto_opcional("Nuevo modelo", v.modelo)
    
    tipos = ["Sedán", "SUV", "Pickup", "Hatchback", "Deportivo", "Camión", "Motocicleta"]
    print("\nTipos disponibles:")
    for i, t in enumerate(tipos, 1):
        print(f"{i}) {t} {'<- Actual' if t == v.tipo else ''}")
    
    try:
        nuevo_tipo_input = input("Nuevo tipo (número o Enter para mantener actual): ").strip()
        if nuevo_tipo_input == "":
            nuevo_tipo = v.tipo
        else:
            idx = int(nuevo_tipo_input) - 1
            if 0 <= idx < len(tipos):
                nuevo_tipo = tipos[idx]
            else:
                print("⚠ Opción inválida. Se mantiene el tipo actual."); nuevo_tipo = v.tipo
    except:
        print("⚠ Opción inválida. Se mantiene el tipo actual."); nuevo_tipo = v.tipo
    
    nuevo_color = leer_texto_opcional("Nuevo color", v.color)
    
    estados = ["Activo", "Inactivo", "En Mantenimiento", "En Reparación", "Vendido"]
    print("\nEstados disponibles:")
    for i, e in enumerate(estados, 1):
        print(f"{i}) {e} {'<- Actual' if e == v.estado else ''}")
    
    try:
        nuevo_estado_input = input("Nuevo estado (número o Enter para mantener actual): ").strip()
        if nuevo_estado_input == "":
            nuevo_estado = v.estado
        else:
            idx = int(nuevo_estado_input) - 1
            if 0 <= idx < len(estados):
                nuevo_estado = estados[idx]
            else:
                print("⚠ Opción inválida. Se mantiene el estado actual."); nuevo_estado = v.estado
    except:
        print("⚠ Opción inválida. Se mantiene el estado actual."); nuevo_estado = v.estado

    vehiculos[placa] = Vehiculo(placa, nueva_marca, nuevo_modelo, nuevo_tipo, nuevo_color, nuevo_estado)
    guardar()
    print("✅ Vehículo actualizado y guardado.")

def eliminar_vehiculo():
    print("\n== Eliminar Vehículo ==")
    placa = leer_texto("Placa del vehículo a eliminar: ", regex=r'^[A-Za-z]{3}[-]?[0-9]{3}$').upper()
    
    if placa not in vehiculos:
        print("⚠ No existe un vehículo con esa placa."); return

    v = vehiculos[placa]
    print(f"Vehículo a eliminar: {v.marca} {v.modelo} ({v.placa}) - {v.estado}")
    
    if confirmar("¿Está seguro de que desea eliminar este vehículo? (s/n): "):
        del vehiculos[placa]
        guardar()
        print("✅ Vehículo eliminado y cambios guardados.")
    else:
        print("Operación cancelada.")

# ----- Menú -----
def mostrar_menu() -> int:
    print("\n===== MENÚ VEHÍCULOS =====")
    if CIFRADO_HABILITADO:
        print("🔒 Cifrado César ACTIVADO")
    else:
        print("🔓 Cifrado DESACTIVADO")
    print("1) Crear vehículo")
    print("2) Listar vehículos")
    print("3) Buscar vehículo")
    print("4) Actualizar vehículo")
    print("5) Eliminar vehículo")
    print("6) Configurar cifrado")
    print("0) Salir")
    return leer_entero("Seleccione una opción: ", minimo=0, maximo=6)

def configurar_cifrado():
    global CIFRADO_HABILITADO, DESPLAZAMIENTO_CESAR
    print("\n== Configurar Cifrado César ==")
    print(f"Estado actual: {'ACTIVADO' if CIFRADO_HABILITADO else 'DESACTIVADO'}")
    print(f"Desplazamiento actual: {DESPLAZAMIENTO_CESAR}")
    
    if leer_sn("¿Desea cambiar el estado del cifrado? (s/n): "):
        CIFRADO_HABILITADO = not CIFRADO_HABILITADO
        print(f"Cifrado {'ACTIVADO' if CIFRADO_HABILITADO else 'DESACTIVADO'}")
    
    if CIFRADO_HABILITADO and leer_sn("¿Desea cambiar el desplazamiento? (s/n): "):
        nuevo_desplazamiento = leer_entero("Nuevo desplazamiento (1-25): ", 1, 25)
        DESPLAZAMIENTO_CESAR = nuevo_desplazamiento
        print(f"Desplazamiento cambiado a: {DESPLAZAMIENTO_CESAR}")

# ----- Principal -----
def main():
    cargar()
    while True:
        opcion = mostrar_menu()
        if opcion == 1:
            crear_vehiculo()
        elif opcion == 2:
            listar_vehiculos()
        elif opcion == 3:
            buscar_vehiculo()
        elif opcion == 4:
            actualizar_vehiculo()
        elif opcion == 5:
            eliminar_vehiculo()
        elif opcion == 6:
            configurar_cifrado()
        elif opcion == 0:
            print("👋 Saliendo..."); break

        if opcion != 0 and not leer_sn("\n¿Desea realizar otra operación? (s/n): "):
            print("👋 Hasta luego.")
            break

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        try: 
            guardar()
        except: 
            pass
        print("\n🛑 Interrupción por teclado. Saliendo de forma segura.")