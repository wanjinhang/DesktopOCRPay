# Create a minimal PNG icon
import struct, zlib, os

def create_minimal_png(path, size=64):
    width = height = size
    # Each row: filter byte (0) + RGBA pixels
    raw_data = b''
    for y in range(height):
        raw_data += b'\x00'  # filter byte = None
        for x in range(width):
            # Create a simple gradient blue icon
            r = int(50 + (x/width) * 100)
            g = int(80 + (y/height) * 100)
            b = int(180 + ((x+y)/(2*width)) * 75)
            a = 255
            raw_data += struct.pack('BBBB', r, g, b, a)
    
    def write_chunk(chunk_type, data):
        chunk = chunk_type + data
        return struct.pack('>I', len(data)) + chunk + struct.pack('>I', zlib.crc32(chunk) & 0xffffffff)
    
    # PNG signature
    with open(path, 'wb') as f:
        f.write(b'\x89PNG\r\n\x1a\n')
        # IHDR
        ihdr = struct.pack('>IIBBBBB', width, height, 8, 6, 0, 0, 0)
        f.write(write_chunk(b'IHDR', ihdr))
        # IDAT
        compressed = zlib.compress(raw_data)
        f.write(write_chunk(b'IDAT', compressed))
        # IEND
        f.write(write_chunk(b'IEND', b''))

script_dir = os.path.dirname(os.path.abspath(__file__))
icon_path = os.path.join(script_dir, 'icon.png')
create_minimal_png(icon_path)
print(f"Icon created at: {icon_path}")
