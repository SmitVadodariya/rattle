.section .text.k20_take,"",@
.type k20_take,@function
k20_take:
  .functype k20_take (i32) -> (i32)
  .local i32, i32, i32, i32, i32, i32, i32, i32, i32, i32, i32, i32, i32, i32, i32, i32, i32, i32, i32, i32
  i32.const k20_workspace+160
  local.set 2
  i32.const 4
  local.set 5
  local.get 5
  i32.const k20_workspace+64
  i32.gt_u
  local.set 4
  local.get 4
  if
  local.get 0
  local.set 7
  local.get 7
  i32.load 0
  local.set 6
  local.get 6
  return
  else
  end_if
  local.get 0
  local.set 8
  local.get 8
  i32.load 0
  local.set 9
  local.get 2
  local.get 9
  i32.store 0
  local.get 2
  local.set 11
  local.get 11
  local.set 10
  local.get 10
  i32.load 0
  local.set 3
  local.get 2
  i32.load 0
  local.set 13
  i32.const 0
  local.set 12
  local.get 3
  local.set 1
  local.get 1
  return
  unreachable
  end_function
.section .text.k20_next,"",@
.type k20_next,@function
.globl k20_next
.hidden k20_next
k20_next:
  .functype k20_next (i32) -> (i32)
  .local i32, i32, i32, i32, i32, i32, i32, i32, i32, i32, i32, i32, i32, i32, i32, i32, i32, i32
  local.get 0
  i32.const 0
  i32.add
  i32.load 0
  local.set 2
  block void
  block void
  block void
  block void
  i32.const 7
  local.set 5
  local.get 2
  local.get 5
  i32.ge_u
  local.set 3
  local.get 3
  if
  else
  br 1
  end_if
  br 1
  end_block
  local.get 0
  i32.const 4
  i32.add
  i32.load 0
  local.set 6
  local.get 2
  local.get 6
  i32.eq
  local.set 4
  local.get 4
  if
  else
  br 2
  end_if
  end_block
  i32.const k20_workspace+128
  i32.const 0
  i32.store 0
  i32.const k20_workspace+128
  local.set 7
  local.get 7
  return
  end_block
  end_block
  local.get 2
  i32.const 1
  i32.add
  local.set 8
  local.get 0
  i32.const 0
  i32.add
  local.get 8
  i32.store 0
  local.get 2
  local.set 10
  local.get 0
  i32.const 8
  i32.add
  local.get 10
  i32.const 4
  i32.mul
  i32.add
  local.set 18
  local.get 18
  local.set 11
  local.get 11
  call k20_take
  local.set 9
  i32.const k20_workspace+128
  i32.const 1
  i32.store 0
  i32.const k20_workspace+132
  local.get 9
  i32.store 0
  i32.const k20_workspace+128
  local.set 1
  local.get 1
  return
  unreachable
  end_function
.section .text.k20_u32_no_drop,"",@
.type k20_u32_no_drop,@function
k20_u32_no_drop:
  .functype k20_u32_no_drop () -> (i32)
  .local i32, i32
  i32.const 1
  local.set 0
  local.get 0
  return
  unreachable
  end_function
.section .text.k20_slot_no_drop,"",@
.type k20_slot_no_drop,@function
k20_slot_no_drop:
  .functype k20_slot_no_drop () -> (i32)
  .local i32, i32
  i32.const 1
  local.set 0
  local.get 0
  return
  unreachable
  end_function
.section .text.k20_resolve_drop,"",@
.type k20_resolve_drop,@function
k20_resolve_drop:
  .functype k20_resolve_drop () -> (i32)
  .local i32, i32, i32
  call k20_u32_no_drop
  local.set 1
  local.get 1
  i32.eqz
  local.set 0
  local.get 0
  return
  unreachable
  end_function
.section .text.k20_clear,"",@
.type k20_clear,@function
k20_clear:
  .functype k20_clear (i32) -> (i32)
  .local i32, i32, i32, i32, i32, i32, i32
  local.get 0
  i32.const 0
  i32.add
  local.set 1
  local.get 1
  i32.const 0
  i32.add
  local.set 5
  local.get 5
  local.set 2
  i32.const 4
  local.set 3
  i32.const 7
  local.set 4
  call k20_slot_no_drop
  local.set 6
  local.get 6
  if
  i32.const 0
  return
  else
  unreachable
  end_if
  unreachable
  unreachable
  end_function
.section .text.k20_drop_array,"",@
.type k20_drop_array,@function
k20_drop_array:
  .functype k20_drop_array (i32, i32, i32, i32) -> (i32)
  .local i32, i32
  call k20_resolve_drop
  local.set 5
  local.get 5
  i32.eqz
  local.set 4
  local.get 4
  if
  i32.const 0
  return
  else
  unreachable
  end_if
  unreachable
  unreachable
  end_function
.section .text.k20_drop_window,"",@
.type k20_drop_window,@function
k20_drop_window:
  .functype k20_drop_window (i32) -> (i32)
  .local i32, i32, i32, i32, i32, i32
  local.get 0
  i32.const 8
  i32.add
  local.set 1
  local.get 1
  call k20_clear
  local.set 5
  i32.const 0
  return
  unreachable
  end_function
.section .text.k20_drop_iter,"",@
.type k20_drop_iter,@function
.globl k20_drop_iter
.hidden k20_drop_iter
k20_drop_iter:
  .functype k20_drop_iter (i32) -> (i32)
  .local i32, i32, i32, i32, i32, i32, i32, i32, i32, i32, i32, i32, i32, i32, i32, i32
  local.get 0
  i32.const 0
  i32.add
  local.set 1
  local.get 1
  i32.const 0
  i32.add
  i32.load 0
  local.set 5
  local.get 1
  i32.const 4
  i32.add
  i32.load 0
  local.set 6
  local.get 5
  local.set 2
  local.get 6
  local.set 3
  local.get 1
  i32.const 0
  i32.add
  local.get 3
  i32.store 0
  local.get 1
  i32.const 8
  i32.add
  local.set 9
  local.get 9
  i32.const 0
  i32.add
  local.set 8
  i32.const 7
  local.set 13
  local.get 8
  local.get 13
  local.get 2
  local.get 3
  call k20_drop_array
  local.set 10
  local.get 0
  i32.const 0
  i32.add
  local.set 11
  local.get 11
  call k20_drop_window
  local.set 15
  i32.const 0
  return
  unreachable
  end_function
.section .text.k20_from_array,"",@
.type k20_from_array,@function
k20_from_array:
  .functype k20_from_array (i32) -> (i32)
  .local i32, i32
  i32.const k20_workspace+320
  local.get 0
  i32.const 28
  memory.copy 0, 0
  i32.const k20_workspace+320
  local.set 1
  local.get 1
  return
  unreachable
  end_function
.section .text.k20_init,"",@
.type k20_init,@function
.globl k20_init
.hidden k20_init
k20_init:
  .functype k20_init (i32) -> (i32)
  .local i32, i32, i32, i32, i32
  i32.const 7
  local.set 3
  local.get 0
  call k20_from_array
  local.set 4
  i32.const k20_workspace+384
  i32.const 0
  i32.store 0
  i32.const k20_workspace+388
  local.get 3
  i32.store 0
  i32.const k20_workspace+392
  local.get 4
  i32.const 28
  memory.copy 0, 0
  i32.const k20_workspace+384
  local.set 2
  i32.const k20_workspace+64
  local.get 2
  i32.const 36
  memory.copy 0, 0
  i32.const k20_workspace+64
  local.set 1
  local.get 1
  return
  unreachable
  end_function
.section .text.k20_scalar_add,"",@
.type k20_scalar_add,@function
k20_scalar_add:
  .functype k20_scalar_add (i32, i32) -> (i32)
  local.get 0
  local.get 1
  i32.add
  end_function
.section .text.k20_scalar_mul,"",@
.type k20_scalar_mul,@function
k20_scalar_mul:
  .functype k20_scalar_mul (i32, i32) -> (i32)
  local.get 0
  local.get 1
  i32.mul
  end_function
.section .text.core_scalar,"",@
.type core_scalar,@function
.globl core_scalar
.hidden core_scalar
core_scalar:
  .functype core_scalar (i32, i32) -> (i32)
  local.get 0
  local.get 1
  call k20_scalar_add
  local.get 1
  call k20_scalar_mul
  end_function
.section .bss.k20_workspace,"",@
.globl k20_workspace
.hidden k20_workspace
.type k20_workspace,@object
.p2align 4
k20_workspace:
  .zero 512
.size k20_workspace, 512
