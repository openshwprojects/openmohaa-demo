//
// Free Base player state machine - legs (CC0)
//
// Loaded by the game module as <g_statefile>_Legs.st (default g_statefile
// is "global/mike").  Legs animations are only chosen when a state is
// entered, so every movement direction gets its own state.
//

state STAND
{
	movetype legs

	entrycommands
	{
		modheight "stand"
		moveposflags "standing"
	}

	legs
	{
		stand_idle : default
	}

	states
	{
		KILLED       : KILLED
		CROUCH_IDLE  : CROUCH
		JUMP_START   : +JUMP ONGROUND
		FALL         : !ONGROUND
		MOVE_FORWARD : FORWARD
		MOVE_BACK    : BACKWARD
		MOVE_LEFT    : STRAFE_LEFT
		MOVE_RIGHT   : STRAFE_RIGHT
	}
}

state MOVE_FORWARD
{
	movetype legs

	entrycommands
	{
		modheight "stand"
		moveposflags "standing" "running"
	}

	legs
	{
		run_forward  : RUN
		walk_forward : default
	}

	states
	{
		KILLED      : KILLED
		CROUCH_IDLE : CROUCH
		JUMP_START  : +JUMP ONGROUND
		FALL        : !ONGROUND
		MOVE_BACK   : BACKWARD
		STAND       : !FORWARD
	}
}

state MOVE_BACK
{
	movetype legs

	entrycommands
	{
		modheight "stand"
		moveposflags "standing" "running"
	}

	legs
	{
		run_backward  : RUN
		walk_backward : default
	}

	states
	{
		KILLED       : KILLED
		CROUCH_IDLE  : CROUCH
		JUMP_START   : +JUMP ONGROUND
		FALL         : !ONGROUND
		MOVE_FORWARD : FORWARD
		STAND        : !BACKWARD
	}
}

state MOVE_LEFT
{
	movetype legs

	entrycommands
	{
		modheight "stand"
		moveposflags "standing" "running"
	}

	legs
	{
		strafe_left : default
	}

	states
	{
		KILLED       : KILLED
		CROUCH_IDLE  : CROUCH
		JUMP_START   : +JUMP ONGROUND
		FALL         : !ONGROUND
		MOVE_FORWARD : FORWARD
		MOVE_BACK    : BACKWARD
		MOVE_RIGHT   : STRAFE_RIGHT
		STAND        : !STRAFE_LEFT
	}
}

state MOVE_RIGHT
{
	movetype legs

	entrycommands
	{
		modheight "stand"
		moveposflags "standing" "running"
	}

	legs
	{
		strafe_right : default
	}

	states
	{
		KILLED       : KILLED
		CROUCH_IDLE  : CROUCH
		JUMP_START   : +JUMP ONGROUND
		FALL         : !ONGROUND
		MOVE_FORWARD : FORWARD
		MOVE_BACK    : BACKWARD
		MOVE_LEFT    : STRAFE_LEFT
		STAND        : !STRAFE_RIGHT
	}
}

state CROUCH_IDLE
{
	movetype legs

	entrycommands
	{
		modheight "duck"
		moveposflags "crouching"
	}

	legs
	{
		crouch_idle : default
	}

	states
	{
		KILLED      : KILLED
		STAND       : !CROUCH CAN_STAND
		FALL        : !ONGROUND
		CROUCH_MOVE : FORWARD
		CROUCH_MOVE : BACKWARD
		CROUCH_MOVE : STRAFE_LEFT
		CROUCH_MOVE : STRAFE_RIGHT
	}
}

state CROUCH_MOVE
{
	movetype legs

	entrycommands
	{
		modheight "duckrun"
		moveposflags "crouching" "walking"
	}

	legs
	{
		crouch_walk : default
	}

	states
	{
		KILLED      : KILLED
		STAND       : !CROUCH CAN_STAND
		FALL        : !ONGROUND
		CROUCH_IDLE : !FORWARD !BACKWARD !STRAFE_LEFT !STRAFE_RIGHT
	}
}

state JUMP_START
{
	movetype legs

	entrycommands
	{
		modheight "stand"
		jump 52
		moveposflags "offground"
	}

	legs
	{
		jump : default
	}

	states
	{
		KILLED : KILLED
		FALL   : ANIMDONE_LEGS
	}
}

state FALL
{
	movetype legs

	entrycommands
	{
		moveposflags "offground" "falling"
	}

	legs
	{
		fall : default
	}

	states
	{
		KILLED : KILLED
		LAND   : ONGROUND
	}
}

state LAND
{
	movetype legs

	entrycommands
	{
		modheight "stand"
		moveposflags "standing"
	}

	legs
	{
		land : default
	}

	states
	{
		KILLED       : KILLED
		MOVE_FORWARD : FORWARD
		MOVE_BACK    : BACKWARD
		MOVE_LEFT    : STRAFE_LEFT
		MOVE_RIGHT   : STRAFE_RIGHT
		STAND        : ANIMDONE_LEGS
	}
}

state KILLED
{
	movetype legs

	entrycommands
	{
		moveposflags "standing"
	}

	legs
	{
		death : default
	}

	states
	{
	}
}
