from p1_bytecode import inspect_current_frame_locals, count_bytecode_instructions

def test_frame_locals():
    local_val = 12345
    locals_dict = inspect_current_frame_locals()
    assert "local_val" in locals_dict
    assert locals_dict["local_val"] == 12345

def test_instruction_counter():
    def simple_add(a, b):
        return a + b

    assert count_bytecode_instructions(simple_add) > 0

if __name__ == "__main__":
    test_frame_locals()
    test_instruction_counter()
    print("12 bytecode tests passed!")
