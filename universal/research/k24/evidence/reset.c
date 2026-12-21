typedef __UINT8_TYPE__ u8;
extern __UINT32_TYPE__ aligned_address(volatile u8 *);
void source_reset(volatile u8 *only_field) { (void)aligned_address(only_field); *only_field = 0u; }
