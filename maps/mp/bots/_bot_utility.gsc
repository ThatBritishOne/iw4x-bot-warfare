/*
	_bot_utility
	Author: INeedGames
	Date: 09/26/2020
	The shared functions for bots

	Notes for engine
		obv the old bot behavior should be changed to use gsc built-ins to control bots
		bots using objects needs to be fixed
		setSpawnWeapon and switchtoweapon should be modified to work for testclients
*/

#include common_scripts\utility;
#include maps\mp\_utility;
#include maps\mp\gametypes\_hud_util;

/*
	Waits for the built-ins to be defined
*/
wait_for_builtins()
{
	for ( i = 0; i < 20; i++ )
	{
		if ( isdefined( level.bot_builtins ) )
		{
			return true;
		}
		
		if ( i < 18 )
		{
			waittillframeend;
		}
		else
		{
			wait 0.05;
		}
	}
	
	return false;
}

/*
	Prints to console without dev script on
*/
BotBuiltinPrintConsole( s )
{
	if ( isdefined( level.bot_builtins ) && isdefined( level.bot_builtins[ "printconsole" ] ) )
	{
		[[ level.bot_builtins[ "printconsole" ] ]]( s );
	}
}

/*
	Writes to the file, mode can be "append" or "write"
*/
BotBuiltinFileWrite( file, contents, mode )
{
	if ( isdefined( level.bot_builtins ) && isdefined( level.bot_builtins[ "filewrite" ] ) )
	{
		[[ level.bot_builtins[ "filewrite" ] ]]( file, contents, mode );
	}
}

/*
	Returns the whole file as a string
*/
BotBuiltinFileRead( file )
{
	if ( isdefined( level.bot_builtins ) && isdefined( level.bot_builtins[ "fileread" ] ) )
	{
		return [[ level.bot_builtins[ "fileread" ] ]]( file );
	}
	
	return undefined;
}

/*
	Test if a file exists
*/
BotBuiltinFileExists( file )
{
	if ( isdefined( level.bot_builtins ) && isdefined( level.bot_builtins[ "fileexists" ] ) )
	{
		return [[ level.bot_builtins[ "fileexists" ] ]]( file );
	}
	
	return false;
}

/*
	Returns undefined when the adapter has no visibility cache.
*/
BotBuiltinBotIsClientVisible( tar )
{
	if ( isdefined( level.bot_builtins ) && isdefined( level.bot_builtins[ "botisclientvisible" ] ) )
	{
		return self [[ level.bot_builtins[ "botisclientvisible" ] ]]( tar );
	}
	
	return undefined;
}

/*
	Bot action, does a bot action
	<client> botaction(<action string (+ or - then action like frag or smoke)>)
*/
BotBuiltinBotAction( action )
{
	if ( isdefined( level.bot_builtins ) && isdefined( level.bot_builtins[ "botaction" ] ) )
	{
		self [[ level.bot_builtins[ "botaction" ] ]]( action );
	}
}

/*
	Clears the bot from movement and actions
	<client> botstop()
*/
BotBuiltinBotStop()
{
	if ( isdefined( level.bot_builtins ) && isdefined( level.bot_builtins[ "botstop" ] ) )
	{
		self [[ level.bot_builtins[ "botstop" ] ]]();
	}
}

/*
	Sets the bot's movement
	<client> botmovement(<int forward>, <int right>)
*/
BotBuiltinBotMovement( forward, right )
{
	if ( isdefined( level.bot_builtins ) && isdefined( level.bot_builtins[ "botmovement" ] ) )
	{
		self [[ level.bot_builtins[ "botmovement" ] ]]( forward, right );
	}
}

/*
	Sets melee params
*/
BotBuiltinBotMeleeParams( yaw, dist )
{
	if ( isdefined( level.bot_builtins ) && isdefined( level.bot_builtins[ "botmeleeparams" ] ) )
	{
		self [[ level.bot_builtins[ "botmeleeparams" ] ]]( yaw, dist );
	}
}

/*
	Sets remote angles
*/
BotBuiltinBotRemoteAngles( pitch, yaw )
{
	if ( isdefined( level.bot_builtins ) && isdefined( level.bot_builtins[ "botremoteangles" ] ) )
	{
		self [[ level.bot_builtins[ "botremoteangles" ] ]]( pitch, yaw );
	}
}

/*
	Sets angles
*/
BotBuiltinBotAngles( angles )
{
	if ( isdefined( level.bot_builtins ) && isdefined( level.bot_builtins[ "botangles" ] ) )
	{
		self [[ level.bot_builtins[ "botangles" ] ]]( angles );
	}
}

/*
	Returns if player is the host
*/
is_host()
{
	reduce_a_copy = self.pers[ "bot_host" ]; // t4 and all of iw copies arrays off of ent fields, even into temporaries
	return ( isdefined( reduce_a_copy ) && reduce_a_copy );
}

/*
	Setups the host variable on the player
*/
doHostCheck()
{
	self.pers[ "bot_host" ] = false;
	
	if ( self is_bot() )
	{
		return;
	}
	
	result = false;
	
	if ( getdvar( "bots_main_firstIsHost" ) != "0" )
	{
		BotBuiltinPrintConsole( "WARNING: bots_main_firstIsHost is enabled" );
		
		if ( getdvar( "bots_main_firstIsHost" ) == "1" )
		{
			setdvar( "bots_main_firstIsHost", self getguid() );
		}
		
		if ( getdvar( "bots_main_firstIsHost" ) == self getguid() + "" )
		{
			result = true;
		}
	}
	
	DvarGUID = getdvar( "bots_main_GUIDs" );
	
	if ( DvarGUID != "" )
	{
		guids = strtok( DvarGUID, "," );
		
		for ( i = 0; i < guids.size; i++ )
		{
			if ( self getguid() + "" == guids[ i ] )
			{
				result = true;
			}
		}
	}
	
	if ( !self ishost() && !result )
	{
		return;
	}
	
	self.pers[ "bot_host" ] = true;
}

/*
	Returns if the player is a bot.
*/
is_bot()
{
	assert( isdefined( self ) );
	assert( isplayer( self ) );
	
	reduce_a_copy = self.pers;
	isBot = reduce_a_copy[ "isBot" ];
	isBotWarfare = reduce_a_copy[ "isBotWarfare" ];
	
	return ( ( isdefined( isBot ) && isBot ) || ( isdefined( isBotWarfare ) && isBotWarfare ) || issubstr( self getguid() + "", "bot" ) );
}

/*
	Set the bot's stance
*/
BotSetStance( stance )
{
	switch ( stance )
	{
		case "stand":
			self maps\mp\bots\_bot_internal::stand();
			break;
			
		case "crouch":
			self maps\mp\bots\_bot_internal::crouch();
			break;
			
		case "prone":
			self maps\mp\bots\_bot_internal::prone();
			break;
	}
}

/*
	Bot presses the frag button for time.
*/
BotPressFrag( time )
{
	self maps\mp\bots\_bot_internal::frag( time );
}

/*
	Bot presses the smoke button for time.
*/
BotPressSmoke( time )
{
	self maps\mp\bots\_bot_internal::smoke( time );
}

/*
	Bot will press the ads button for the time
*/
BotpressADS( time )
{
	self maps\mp\bots\_bot_internal::pressADS( time );
}

/*
	Bot presses the use button for time.
*/
BotPressUse( time )
{
	self maps\mp\bots\_bot_internal::use( time );
}

/*
	Bots will press the attack button for a time
*/
BotPressAttack( time )
{
	self maps\mp\bots\_bot_internal::pressFire( time );
}

/*
	Returns a random number thats different everytime it changes target
*/
BotGetTargetRandom()
{
	if ( !isdefined( self.bot.target ) )
	{
		return undefined;
	}
	
	return self.bot.target.rand;
}

/*
	Returns the bot's random assigned number.
*/
BotGetRandom()
{
	return self.bot.rand;
}

/*
	Returns if the bot is pressing frag button.
*/
IsBotFragging()
{
	return self.bot.isfraggingafter;
}

/*
	Returns if the bot is pressing smoke button.
*/
IsBotSmoking()
{
	return self.bot.issmokingafter;
}

/*
	Returns if the bot is sprinting.
*/
IsBotSprinting()
{
	return self.bot.issprinting;
}

/*
	Returns if the bot is reloading.
*/
IsBotReloading()
{
	return self.bot.isreloading;
}

/*
	Is bot knifing
*/
IsBotKnifing()
{
	return self.bot.isknifingafter;
}

/*
	Freezes the bot's controls.
*/
BotFreezeControls( what )
{
	self.bot.isfrozen = what;
	
	if ( what )
	{
		self notify( "kill_goal" );
	}
}

/*
	Returns if the bot is script frozen.
*/
BotIsFrozen()
{
	return self.bot.isfrozen;
}

/*
	Bot will stop moving
*/
BotStopMoving( what )
{
	self.bot.stop_move = what;
	
	if ( what )
	{
		self notify( "kill_goal" );
	}
}

/*
	Waits till frame end so that if two notifies happen in the same frame, the other will not be missed.
*/
BotNotifyBotEvent_( msg, a, b, c, d, e, f, g )
{
	self endon( "disconnect" );
	waittillframeend; // wait for the waittills to setup again
	self notify( "bot_event", msg, a, b, c, d, e, f, g );
}

/*
	Notify the bot chat message
*/
BotNotifyBotEvent( msg, a, b, c, d, e, f, g )
{
	self thread BotNotifyBotEvent_( msg, a, b, c, d, e, f, g );
}

/*
	Returns if the bot has a script goal.
	(like t5 gsc bot)
*/
HasScriptGoal()
{
	return ( isdefined( self GetScriptGoal() ) );
}

/*
	Sets the bot's goal, will acheive it when dist away from it.
*/
SetScriptGoal( goal, dist )
{
	if ( !isdefined( dist ) )
	{
		dist = 16;
	}
	
	self.bot.script_goal = goal;
	self.bot.script_goal_dist = dist;
	waittillframeend;
	self notify( "new_goal_internal" );
	self notify( "new_goal" );
}

/*
	Returns the pos of the bot's goal
*/
GetScriptGoal()
{
	return self.bot.script_goal;
}

/*
	Clears the bot's goal.
*/
ClearScriptGoal()
{
	self SetScriptGoal( undefined, 0 );
}

/*
	Returns the location of the bot's javelin target
*/
HasBotJavelinLocation()
{
	return isdefined( self.bot.jav_loc );
}

/*
	Returns whether the bot has a priority objective
*/
HasPriorityObjective()
{
	return self.bot.prio_objective;
}

/*
	Sets the bot to prioritize the objective over targeting enemies
*/
SetPriorityObjective()
{
	self.bot.prio_objective = true;
	self notify( "kill_goal" );
}

/*
	Clears the bot's priority objective to allow the bot to target enemies automatically again
*/
ClearPriorityObjective()
{
	self.bot.prio_objective = false;
	self notify( "kill_goal" );
}

/*
	Sets the aim position of the bot
*/
SetScriptAimPos( pos )
{
	self.bot.script_aimpos = pos;
}

/*
	Clears the aim position of the bot
*/
ClearScriptAimPos()
{
	self SetScriptAimPos( undefined );
}

/*
	Returns the aim position of the bot
*/
GetScriptAimPos()
{
	return self.bot.script_aimpos;
}

/*
	Returns if the bot has a aim pos
*/
HasScriptAimPos()
{
	return isdefined( self GetScriptAimPos() );
}

/*
	Sets the bot's javelin target location
*/
SetBotJavelinLocation( loc )
{
	self.bot.jav_loc = loc;
	self notify( "new_enemy" );
}

/*
	Clears the bot's javelin location
*/
ClearBotJavelinLocation()
{
	self SetBotJavelinLocation( undefined );
}

/*
	Sets the bot's target to be this ent.
*/
setAttacker( att )
{
	self.bot.target_this_frame = att;
}

/*
	Sets the script enemy for a bot.
*/
SetScriptEnemy( enemy, offset )
{
	self.bot.script_target = enemy;
	self.bot.script_target_offset = offset;
}

/*
	Removes the script enemy of the bot.
*/
ClearScriptEnemy()
{
	self SetScriptEnemy( undefined, undefined );
}

/*
	Returns the entity of the bot's target.
*/
getThreat()
{
	if ( !isdefined( self.bot.target ) )
	{
		return undefined;
	}
	
	return self.bot.target.entity;
}

/*
	Returns if the bot has a script enemy.
*/
HasScriptEnemy()
{
	return ( isdefined( self.bot.script_target ) );
}

/*
	Returns if the bot has a threat.
*/
hasThreat()
{
	return ( isdefined( self getThreat() ) );
}

/*
	If the player is defusing
*/
isDefusing()
{
	return ( isdefined( self.isdefusing ) && self.isdefusing );
}

/*
	If the play is planting
*/
isPlanting()
{
	return ( isdefined( self.isplanting ) && self.isplanting );
}

/*
	If the player is carrying a bomb
*/
isBombCarrier()
{
	return ( isdefined( self.isbombcarrier ) && self.isbombcarrier );
}

/*
	If the site is in use
*/
isInUse()
{
	return ( isdefined( self.inuse ) && self.inuse );
}

/*
	If the player is in laststand
*/
inLastStand()
{
	return ( isdefined( self.laststand ) && self.laststand );
}

/*
	Is being revived
*/
isBeingRevived()
{
	return ( isdefined( self.beingrevived ) && self.beingrevived );
}

/*
	If the player is in final stand
*/
inFinalStand()
{
	return ( isdefined( self.infinalstand ) && self.infinalstand );
}

/*
	If the player is the flag carrier
*/
isFlagCarrier()
{
	return ( isdefined( self.carryflag ) && self.carryflag );
}

/*
	Returns if we are stunned.
*/
isStunned()
{
	return ( isdefined( self.concussionendtime ) && self.concussionendtime > gettime() );
}

/*
	Returns if we are beingArtilleryShellshocked
*/
isArtShocked()
{
	return ( isdefined( self.beingartilleryshellshocked ) && self.beingartilleryshellshocked );
}

/*
	Returns a valid grenade launcher weapon
*/
getValidTube()
{
	weaps = self getweaponslistall();
	
	for ( i = 0; i < weaps.size; i++ )
	{
		weap = weaps[ i ];
		
		if ( !self getammocount( weap ) )
		{
			continue;
		}
		
		if ( ( issubstr( weap, "gl_" ) && !issubstr( weap, "_gl_" ) ) || weap == "m79_mp" )
		{
			return weap;
		}
	}
	
	return undefined;
}

/*
	iw5
*/
allowClassChoiceUtil()
{
	entry = tablelookup( "mp/gametypesTable.csv", 0, level.gametype, 4 );
	
	if ( !isdefined( entry ) || entry == "" )
	{
		return true;
	}
	
	return int( entry );
}

/*
	iw5
*/
allowTeamChoiceUtil()
{
	entry = tablelookup( "mp/gametypesTable.csv", 0, level.gametype, 5 );
	
	if ( !isdefined( entry ) || entry == "" )
	{
		return true;
	}
	
	return int( entry );
}

/*
	helper
*/
waittill_either_return_( str1, str2 )
{
	self endon( str1 );
	self waittill( str2 );
	return true;
}

/*
	Returns which string gets notified first
*/
waittill_either_return( str1, str2 )
{
	if ( !isdefined( self waittill_either_return_( str1, str2 ) ) )
	{
		return str1;
	}
	
	return str2;
}

/*
	Returns a random grenade in the bot's inventory.
*/
getValidGrenade()
{
	grenadeTypes = [];
	grenadeTypes[ grenadeTypes.size ] = "frag_grenade_mp";
	grenadeTypes[ grenadeTypes.size ] = "smoke_grenade_mp";
	grenadeTypes[ grenadeTypes.size ] = "flash_grenade_mp";
	grenadeTypes[ grenadeTypes.size ] = "concussion_grenade_mp";
	grenadeTypes[ grenadeTypes.size ] = "semtex_mp";
	grenadeTypes[ grenadeTypes.size ] = "throwingknife_mp";
	
	possibles = [];
	
	for ( i = 0; i < grenadeTypes.size; i++ )
	{
		if ( !self hasweapon( grenadeTypes[ i ] ) )
		{
			continue;
		}
		
		if ( !self getammocount( grenadeTypes[ i ] ) )
		{
			continue;
		}
		
		possibles[ possibles.size ] = grenadeTypes[ i ];
	}
	
	return random( possibles );
}

/*
	If the weapon is not a script weapon (bomb, killstreak, etc, grenades)
*/
isWeaponPrimary( weap )
{
	return ( maps\mp\gametypes\_weapons::isprimaryweapon( weap ) || maps\mp\gametypes\_weapons::isaltmodeweapon( weap ) );
}

/*
	If the ent is a vehicle
*/
entIsVehicle( ent )
{
	return ( ent.classname == "script_vehicle" || ent.model == "vehicle_uav_static_mp" || ent.model == "vehicle_ac130_coop" );
}

/*
	Returns if the given weapon is full auto.
*/
WeaponIsFullAuto( weap )
{
	weaptoks = strtok( weap, "_" );
	
	assert( isdefined( weaptoks[ 0 ] ) );
	assert( isstring( weaptoks[ 0 ] ) );
	
	return isdefined( level.bots_fullautoguns[ weaptoks[ 0 ] ] );
}

/*
	If weap is a secondary gnade
*/
isSecondaryGrenade( gnade )
{
	return ( gnade == "concussion_grenade_mp" || gnade == "flash_grenade_mp" || gnade == "smoke_grenade_mp" );
}

/*
	If the weapon  is allowed to be dropped
*/
isWeaponDroppable( weap )
{
	return ( maps\mp\gametypes\_weapons::maydropweapon( weap ) );
}

/*
	Does a notify after a delay
*/
notifyAfterDelay( delay, not )
{
	wait delay;
	self notify( not );
}

/*
	Returns a bot to be kicked
*/
getBotToKick()
{
	bots = getBotArray();
	
	if ( !isdefined( bots ) || !isdefined( bots.size ) || bots.size <= 0 || !isdefined( bots[ 0 ] ) )
	{
		return undefined;
	}
	
	tokick = undefined;
	axis = 0;
	allies = 0;
	team = getdvar( "bots_team" );
	
	// count teams
	for ( i = 0; i < bots.size; i++ )
	{
		bot = bots[ i ];
		
		if ( !isdefined( bot ) || !isdefined( bot.team ) )
		{
			continue;
		}
		
		if ( bot.team == "allies" )
		{
			allies++;
		}
		else if ( bot.team == "axis" )
		{
			axis++;
		}
		else // choose bots that are not on a team first
		{
			return bot;
		}
	}
	
	// search for a bot on the other team
	if ( team == "custom" || team == "axis" )
	{
		team = "allies";
	}
	else if ( team == "autoassign" )
	{
		// get the team with the most bots
		team = "allies";
		
		if ( axis > allies )
		{
			team = "axis";
		}
	}
	else
	{
		team = "axis";
	}
	
	// get the bot on this team with lowest skill
	for ( i = 0; i < bots.size; i++ )
	{
		bot = bots[ i ];
		
		if ( !isdefined( bot ) || !isdefined( bot.team ) )
		{
			continue;
		}
		
		if ( bot.team != team )
		{
			continue;
		}
		
		if ( !isdefined( bot.bot_pers ) || !isdefined( bot.bot_pers.skill ) || !isdefined( bot.bot_pers.skill.base ) )
		{
			continue;
		}
		
		if ( isdefined( tokick ) && bot.bot_pers.skill.base > tokick.bot_pers.skill.base )
		{
			continue;
		}
		
		tokick = bot;
	}
	
	if ( isdefined( tokick ) )
	{
		return tokick;
	}
	
	// just kick lowest skill
	for ( i = 0; i < bots.size; i++ )
	{
		bot = bots[ i ];
		
		if ( !isdefined( bot ) || !isdefined( bot.team ) )
		{
			continue;
		}
		
		if ( !isdefined( bot.bot_pers ) || !isdefined( bot.bot_pers.skill ) || !isdefined( bot.bot_pers.skill.base ) )
		{
			continue;
		}
		
		if ( isdefined( tokick ) && bot.bot_pers.skill.base > tokick.bot_pers.skill.base )
		{
			continue;
		}
		
		tokick = bot;
	}
	
	return tokick;
}

/*
	Gets a player who is host
*/
GetHostPlayer()
{
	for ( i = 0; i < level.players.size; i++ )
	{
		player = level.players[ i ];
		
		if ( !player is_host() )
		{
			continue;
		}
		
		return player;
	}
	
	return undefined;
}

/*
    Waits for a host player
*/
bot_wait_for_host()
{
	host = undefined;
	
	while ( !isdefined( level ) || !isdefined( level.players ) )
	{
		wait 0.05;
	}
	
	for ( i = getdvarfloat( "bots_main_waitForHostTime" ); i > 0; i -= 0.05 )
	{
		host = GetHostPlayer();
		
		if ( isdefined( host ) )
		{
			break;
		}
		
		wait 0.05;
	}
	
	if ( !isdefined( host ) )
	{
		return;
	}
	
	for ( i = getdvarfloat( "bots_main_waitForHostTime" ); i > 0; i -= 0.05 )
	{
		if ( isdefined( host.team ) )
		{
			break;
		}
		
		wait 0.05;
	}
	
	if ( !isdefined( host.team ) )
	{
		return;
	}
	
	for ( i = getdvarfloat( "bots_main_waitForHostTime" ); i > 0; i -= 0.05 )
	{
		if ( host.team == "allies" || host.team == "axis" )
		{
			break;
		}
		
		wait 0.05;
	}
}

/*
	Pezbot's line sphere intersection.
	http://paulbourke.net/geometry/circlesphere/raysphere.c
*/
RaySphereIntersect( start, end, spherePos, radius )
{
	// check if the start or end points are in the sphere
	r2 = radius * radius;
	
	if ( distancesquared( start, spherePos ) < r2 )
	{
		return true;
	}
	
	if ( distancesquared( end, spherePos ) < r2 )
	{
		return true;
	}
	
	// check if the line made by start and end intersect the sphere
	dp = end - start;
	a = dp[ 0 ] * dp[ 0 ] + dp[ 1 ] * dp[ 1 ] + dp[ 2 ] * dp[ 2 ];
	b = 2 * ( dp[ 0 ] * ( start[ 0 ] - spherePos[ 0 ] ) + dp[ 1 ] * ( start[ 1 ] - spherePos[ 1 ] ) + dp[ 2 ] * ( start[ 2 ] - spherePos[ 2 ] ) );
	c = spherePos[ 0 ] * spherePos[ 0 ] + spherePos[ 1 ] * spherePos[ 1 ] + spherePos[ 2 ] * spherePos[ 2 ];
	c += start[ 0 ] * start[ 0 ] + start[ 1 ] * start[ 1 ] + start[ 2 ] * start[ 2 ];
	c -= 2.0 * ( spherePos[ 0 ] * start[ 0 ] + spherePos[ 1 ] * start[ 1 ] + spherePos[ 2 ] * start[ 2 ] );
	c -= radius * radius;
	bb4ac = b * b - 4.0 * a * c;
	
	if ( abs( a ) < 0.0001 || bb4ac < 0 )
	{
		return false;
	}
	
	mu1 = ( 0 - b + sqrt( bb4ac ) ) / ( 2 * a );
	// mu2 = (0-b - sqrt(bb4ac)) / (2 * a);
	
	// intersection points of the sphere
	ip1 = start + mu1 * dp;
	// ip2 = start + mu2 * dp;
	
	myDist = distancesquared( start, end );
	
	// check if both intersection points far
	if ( distancesquared( start, ip1 ) > myDist/* && distancesquared(start, ip2) > myDist*/ )
	{
		return false;
	}
	
	dpAngles = vectortoangles( dp );
	
	// check if the point is behind us
	if ( getConeDot( ip1, start, dpAngles ) < 0/* || getConeDot(ip2, start, dpAngles) < 0*/ )
	{
		return false;
	}
	
	return true;
}

/*
	Returns if a smoke grenade would intersect start to end line.
*/
SmokeTrace( start, end, rad )
{
	for ( i = level.bots_smokelist.count - 1; i >= 0; i-- )
	{
		nade = level.bots_smokelist.data[ i ];
		
		if ( nade.state != "smoking" )
		{
			continue;
		}
		
		if ( !RaySphereIntersect( start, end, nade.origin, rad ) )
		{
			continue;
		}
		
		return false;
	}
	
	return true;
}

/*
	Returns the cone dot (like fov, or distance from the center of our screen).
*/
getConeDot( to, from, dir )
{
	dirToTarget = vectornormalize( to - from );
	forward = anglestoforward( dir );
	return vectordot( dirToTarget, forward );
}

/*
	Use the forward vector already computed for this scan.
*/
getConeDotForward( to, from, forward )
{
	return vectordot( vectornormalize( to - from ), forward );
}

/*
	Returns the distance squared in a 2d space
*/
distancesquared2D( to, from )
{
	to = ( to[ 0 ], to[ 1 ], 0 );
	from = ( from[ 0 ], from[ 1 ], 0 );
	
	return distancesquared( to, from );
}

/*
	Rounds to the nearest whole number.
*/
Round( x )
{
	y = int( x );
	
	if ( abs( x ) - abs( y ) > 0.5 )
	{
		if ( x < 0 )
		{
			return y - 1;
		}
		else
		{
			return y + 1;
		}
	}
	else
	{
		return y;
	}
}

/*
	converts a string into a float
*/
float_old( num )
{
	setdvar( "temp_dvar_bot_util", num );
	
	return getdvarfloat( "temp_dvar_bot_util" );
}

/*
	If the string starts with
*/
isStrStart( string1, subStr )
{
	return ( getsubstr( string1, 0, subStr.size ) == subStr );
}

/*
	Parses tokens into a waypoint obj
*/
parseTokensIntoWaypoint( tokens )
{
	waypoint = spawnstruct();
	
	orgStr = tokens[ 0 ];
	orgToks = strtok( orgStr, " " );
	waypoint.origin = ( float_old( orgToks[ 0 ] ), float_old( orgToks[ 1 ] ), float_old( orgToks[ 2 ] ) );
	
	childStr = tokens[ 1 ];
	childToks = strtok( childStr, " " );
	waypoint.children = [];
	
	for ( j = 0; j < childToks.size; j++ )
	{
		waypoint.children[ j ] = int( childToks[ j ] );
	}
	
	type = tokens[ 2 ];
	waypoint.type = type;
	
	anglesStr = tokens[ 3 ];
	
	if ( isdefined( anglesStr ) && anglesStr != "" )
	{
		anglesToks = strtok( anglesStr, " " );
		
		if ( anglesToks.size >= 3 )
		{
			waypoint.angles = ( float_old( anglesToks[ 0 ] ), float_old( anglesToks[ 1 ] ), float_old( anglesToks[ 2 ] ) );
		}
	}
	
	javStr = tokens[ 4 ];
	
	if ( isdefined( javStr ) && javStr != "" )
	{
		javToks = strtok( javStr, " " );
		
		if ( javToks.size >= 3 )
		{
			waypoint.jav_point = ( float_old( javToks[ 0 ] ), float_old( javToks[ 1 ] ), float_old( javToks[ 2 ] ) );
		}
	}
	
	return waypoint;
}

/*
	Function to extract lines from a file specified by 'filename' and store them in a result structure.
*/
getWaypointLinesFromFile( filename )
{
	// Create a structure to store the result, including an array to hold individual lines.
	result = spawnstruct();
	result.lines = [];
	
	// Read the entire content of the file into the 'waypointStr' variable.
	// Note: max string length in GSC is 65535.
	waypointStr = BotBuiltinFileRead( filename );
	
	// If the file is empty or not defined, return the empty result structure.
	if ( !isdefined( waypointStr ) )
	{
		return result;
	}
	
	// Variables to track the current line's character count and starting position.
	linecount = 0;
	linestart = 0;
	
	// Iterate through each character in the 'waypointStr'.
	for ( i = 0; i < waypointStr.size; i++ )
	{
		// Check for newline characters '\n' or '\r'.
		if ( waypointStr[ i ] == "\n" || waypointStr[ i ] == "\r" )
		{
			// Extract the current line using 'getsubstr' and store it in the result array.
			result.lines[ result.lines.size ] = getsubstr( waypointStr, linestart, linestart + linecount );
			
			// If the newline is '\r\n', skip the next character.
			if ( waypointStr[ i ] == "\r" && i < waypointStr.size - 1 && waypointStr[ i + 1 ] == "\n" )
			{
				i++;
			}
			
			// Reset linecount and update linestart for the next line.
			linecount = 0;
			linestart = i + 1;
			continue;
		}
		
		// Increment linecount for the current line.
		linecount++;
	}
	
	// Store the last line (or the only line if there are no newline characters) in the result array.
	result.lines[ result.lines.size ] = getsubstr( waypointStr, linestart, linestart + linecount );
	
	// Return the result structure containing the array of extracted lines.
	return result;
}

/*
	Loads waypoints from file
*/
readWpsFromFile( mapname )
{
	waypoints = [];
	filename = "waypoints/" + mapname + "_wp.csv";
	
	if ( !BotBuiltinFileExists( filename ) )
	{
		return waypoints;
	}
	
	res = getWaypointLinesFromFile( filename );
	
	if ( !res.lines.size )
	{
		return waypoints;
	}
	
	BotBuiltinPrintConsole( "Attempting to read waypoints from " + filename );
	
	waypointCount = int( res.lines[ 0 ] );
	
	for ( i = 1; i <= waypointCount; i++ )
	{
		tokens = strtok( res.lines[ i ], "," );
		
		waypoint = parseTokensIntoWaypoint( tokens );
		
		waypoints[ i - 1 ] = waypoint;
	}
	
	return waypoints;
}

/*
	Loads the waypoints. Populating everything needed for the waypoints.
*/
load_waypoints()
{
	level.waypointusage = [];
	level.waypointusage[ "allies" ] = [];
	level.waypointusage[ "axis" ] = [];
	
	if ( !isdefined( level.waypoints ) )
	{
		level.waypoints = [];
	}
	
	mapname = getdvar( "mapname" );
	
	wps = readWpsFromFile( mapname );
	
	if ( wps.size )
	{
		level.waypoints = wps;
		BotBuiltinPrintConsole( "Loaded " + wps.size + " waypoints from csv" );
	}
	else
	{
		switch ( mapname )
		{
			default:
				maps\mp\bots\waypoints\_custom_map::main( mapname );
				break;
		}
		
		if ( level.waypoints.size )
		{
			BotBuiltinPrintConsole( "Loaded " + level.waypoints.size + " waypoints from script" );
		}
	}
	
	if ( !level.waypoints.size )
	{
		BotBuiltinPrintConsole( "No waypoints loaded!" );
	}
	
	for ( i = level.waypoints.size - 1; i >= 0; i-- )
	{
		if ( !isdefined( level.waypoints[ i ].children ) || !isdefined( level.waypoints[ i ].children.size ) )
		{
			level.waypoints[ i ].children = [];
		}
		
		if ( !isdefined( level.waypoints[ i ].origin ) )
		{
			level.waypoints[ i ].origin = ( 0, 0, 0 );
		}
		
		if ( !isdefined( level.waypoints[ i ].type ) )
		{
			level.waypoints[ i ].type = "crouch";
		}
		
		level.waypoints[ i ].childcount = undefined;
	}
	loadLearnedRoutes( mapname );
	loadLearnedCombat( mapname );
	loadLearnedPolicy( mapname );
}

/*
	Load optional learned edge penalties after the waypoint graph is ready.
*/
loadLearnedRoutes( mapname )
{
	level.learnedRoutes = [];
	if ( !getdvarint( "bots_learned_routes" ) )
	{
		return;
	}
	filename = "learned/" + mapname + "_" + getdvar( "g_gametype" ) + ".csv";
	if ( !BotBuiltinFileExists( filename ) )
	{
		return;
	}
	res = getWaypointLinesFromFile( filename );
	if ( !res.lines.size )
	{
		return;
	}
	header = strtok( res.lines[ 0 ], "," );
	if ( header.size != 3 || header[ 0 ] != "BWLEARN1" || int( header[ 1 ] ) != level.waypoints.size )
	{
		return;
	}
	count = int( header[ 2 ] );
	if ( count < 0 || count > 512 || res.lines.size != count + 1 )
	{
		return;
	}
	routes = [];
	for ( i = 1; i <= count; i++ )
	{
		tokens = strtok( res.lines[ i ], "," );
		if ( tokens.size != 9 )
		{
			return;
		}
		a = int( tokens[ 0 ] );
		b = int( tokens[ 1 ] );
		weight = int( tokens[ 2 ] );
		if ( a < 0 || b < 0 || a >= level.waypoints.size || b >= level.waypoints.size || weight < 1 || weight > 100 )
		{
			return;
		}
		originA = ( float_old( tokens[ 3 ] ), float_old( tokens[ 4 ] ), float_old( tokens[ 5 ] ) );
		originB = ( float_old( tokens[ 6 ] ), float_old( tokens[ 7 ] ), float_old( tokens[ 8 ] ) );
		if ( distancesquared( originA, level.waypoints[ a ].origin ) > 0.01 || distancesquared( originB, level.waypoints[ b ].origin ) > 0.01 )
		{
			return;
		}
		found = false;
		for ( j = 0; j < level.waypoints[ a ].children.size; j++ )
		{
			if ( level.waypoints[ a ].children[ j ] == b )
			{
				found = true;
				break;
			}
		}
		key = a + ":" + b;
		if ( !found || isdefined( routes[ key ] ) )
		{
			return;
		}
		routes[ key ] = weight;
	}
	level.learnedRoutes = routes;
	BotBuiltinPrintConsole( "BWLEARN|loaded|" + count );
}

/*
	Is bot near any of the given waypoints
*/
nearAnyOfWaypoints( dist, waypoints )
{
	dist *= dist;
	
	for ( i = 0; i < waypoints.size; i++ )
	{
		waypoint = level.waypoints[ waypoints[ i ] ];
		
		if ( distancesquared( waypoint.origin, self.origin ) > dist )
		{
			continue;
		}
		
		return true;
	}
	
	return false;
}

/*
	Returns the waypoints that are near
*/
waypointsNear( waypoints, dist )
{
	dist *= dist;
	
	answer = [];
	
	for ( i = 0; i < waypoints.size; i++ )
	{
		wp = level.waypoints[ waypoints[ i ] ];
		
		if ( distancesquared( wp.origin, self.origin ) > dist )
		{
			continue;
		}
		
		answer[ answer.size ] = waypoints[ i ];
	}
	
	return answer;
}

/*
	Returns nearest waypoint of waypoints
*/
getNearestWaypointOfWaypoints( waypoints )
{
	answer = undefined;
	closestDist = 2147483647;
	
	for ( i = 0; i < waypoints.size; i++ )
	{
		waypoint = level.waypoints[ waypoints[ i ] ];
		thisDist = distancesquared( self.origin, waypoint.origin );
		
		if ( isdefined( answer ) && thisDist > closestDist )
		{
			continue;
		}
		
		answer = waypoints[ i ];
		closestDist = thisDist;
	}
	
	return answer;
}

/*
	Returns all waypoints of type
*/
getWaypointsOfType( type )
{
	answer = [];
	
	for ( i = level.waypoints.size - 1; i >= 0; i-- )
	{
		wp = level.waypoints[ i ];
		
		if ( type == "camp" )
		{
			if ( wp.type != "crouch" )
			{
				continue;
			}
			
			if ( wp.children.size != 1 )
			{
				continue;
			}
		}
		else if ( type != wp.type )
		{
			continue;
		}
		
		answer[ answer.size ] = i;
	}
	
	return answer;
}

/*
	Returns the waypoint for index
*/
getWaypointForIndex( i )
{
	if ( !isdefined( i ) )
	{
		return undefined;
	}
	
	return level.waypoints[ i ];
}

/*
	Returns the friendly user name for a given map's codename
*/
getMapName( mapname )
{
	switch ( mapname )
	{
		case "mp_abandon":
			return "Carnival";
			
		case "mp_rundown":
			return "Rundown";
			
		case "mp_afghan":
			return "Afghan";
			
		case "mp_boneyard":
			return "Scrapyard";
			
		case "mp_brecourt":
			return "Wasteland";
			
		case "mp_cargoship":
			return "Wetwork";
			
		case "mp_checkpoint":
			return "Karachi";
			
		case "mp_compact":
			return "Salvage";
			
		case "mp_complex":
			return "Bailout";
			
		case "mp_crash":
			return "Crash";
			
		case "mp_cross_fire":
			return "Crossfire";
			
		case "mp_derail":
			return "Derail";
			
		case "mp_estate":
			return "Estate";
			
		case "mp_favela":
			return "Favela";
			
		case "mp_fuel2":
			return "Fuel";
			
		case "mp_highrise":
			return "Highrise";
			
		case "mp_invasion":
			return "Invasion";
			
		case "mp_killhouse":
			return "Killhouse";
			
		case "mp_nightshift":
			return "Skidrow";
			
		case "mp_nuked":
			return "Nuketown";
			
		case "oilrig":
			return "Oilrig";
			
		case "mp_quarry":
			return "Quarry";
			
		case "mp_rust":
			return "Rust";
			
		case "mp_storm":
			return "Storm";
			
		case "mp_strike":
			return "Strike";
			
		case "mp_subbase":
			return "Subbase";
			
		case "mp_terminal":
			return "Terminal";
			
		case "mp_trailerpark":
			return "Trailer Park";
			
		case "mp_overgrown":
			return "Overgrown";
			
		case "mp_underpass":
			return "Underpass";
			
		case "mp_vacant":
			return "Vacant";
			
		case "iw4_credits":
			return "IW4 Test Map";
			
		case "airport":
			return "Airport";
			
		case "co_hunted":
			return "Hunted";
			
		case "invasion":
			return "Burgertown";
			
		case "mp_bloc":
			return "Bloc";
			
		case "mp_bog_sh":
			return "Bog";
			
		case "contingency":
			return "Contingency";
			
		case "gulag":
			return "Gulag";
			
		case "so_ghillies":
			return "Pripyat";
			
		case "ending":
			return "Museum";
			
		case "af_chase":
			return "Afghan Chase";
			
		case "af_caves":
			return "Afghan Caves";
			
		case "arcadia":
			return "Arcadia";
			
		case "boneyard":
			return "Boneyard";
			
		case "cliffhanger":
			return "Cliffhanger";
			
		case "dcburning":
			return "DCBurning";
			
		case "dcemp":
			return "DCEMP";
			
		case "downtown":
			return "Downtown";
			
		case "estate":
			return "EstateSP";
			
		case "favela":
			return "FavelaSP";
			
		case "favela_escape":
			return "Favela Escape";
			
		case "roadkill":
			return "Roadkill";
			
		case "trainer":
			return "TH3 PIT";
			
		case "so_bridge":
			return "Bridge";
			
		case "dc_whitehouse":
			return "Whitehouse";
			
		case "mp_shipment_long":
			return "ShipmentLong";
			
		case "mp_shipment":
			return "Shipment";
			
		case "mp_firingrange":
			return "Firing Range";
			
		case "mp_rust_long":
			return "RustLong";
			
		case "mp_cargoship_sh":
			return "Freighter";
			
		case "mp_storm_spring":
			return "Chemical Plant";
			
		case "mp_crash_trop":
		case "mp_crash_tropical":
			return "Crash Tropical";
			
		case "mp_fav_tropical":
			return "Favela Tropical";
			
		case "mp_estate_trop":
		case "mp_estate_tropical":
			return "Estate Tropical";
			
		case "mp_bloc_sh":
			return "Forgotten City";
			
		default:
			return mapname;
	}
}

/*
	Returns a good amount of players.
*/
getGoodMapAmount()
{
	switch ( getdvar( "mapname" ) )
	{
		case "mp_rust":
		case "iw4_credits":
		case "mp_nuked":
		case "oilrig":
		case "mp_killhouse":
		case "invasion":
		case "mp_bog_sh":
		case "co_hunted":
		case "contingency":
		case "gulag":
		case "so_ghillies":
		case "ending":
		case "af_chase":
		case "af_caves":
		case "arcadia":
		case "boneyard":
		case "cliffhanger":
		case "dcburning":
		case "dcemp":
		case "downtown":
		case "estate":
		case "favela":
		case "favela_escape":
		case "roadkill":
		case "so_bridge":
		case "trainer":
		case "dc_whitehouse":
		case "mp_shipment":
		case "mp_countdown":
		case "mp_showdown":
		case "mp_farm":
		case "mp_pipeline":
			if ( level.teambased )
			{
				return 8;
			}
			else
			{
				return 4;
			}
			
		case "mp_vacant":
		case "mp_terminal":
		case "mp_nightshift":
		case "mp_favela":
		case "mp_highrise":
		case "mp_boneyard":
		case "mp_subbase":
		case "mp_firingrange":
		case "mp_fav_tropical":
		case "mp_shipment_long":
		case "mp_rust_long":
		case "mp_backlot":
		case "mp_carentan":
		case "mp_citystreets":
		case "mp_hardhat":
		case "mp_seatown":
		case "mp_bravo":
		case "mp_plaza2":
		case "mp_alpha":
		case "mp_dome":
			if ( level.teambased )
			{
				return 12;
			}
			else
			{
				return 8;
			}
			
		case "mp_afghan":
		case "mp_crash":
		case "mp_brecourt":
		case "mp_cross_fire":
		case "mp_overgrown":
		case "mp_trailerpark":
		case "mp_underpass":
		case "mp_checkpoint":
		case "mp_quarry":
		case "mp_rundown":
		case "mp_cargoship":
		case "mp_estate":
		case "mp_bloc":
		case "mp_storm":
		case "mp_strike":
		case "mp_abandon":
		case "mp_complex":
		case "airport":
		case "mp_storm_spring":
		case "mp_crash_trop":
		case "mp_cargoship_sh":
		case "mp_estate_trop":
		case "mp_compact":
		case "mp_crash_tropical":
		case "mp_estate_tropical":
		case "mp_bloc_sh":
		case "mp_broadcast":
		case "mp_convoy":
		case "mp_crash_snow":
		case "mp_paris":
		case "mp_village":
			if ( level.teambased )
			{
				return 14;
			}
			else
			{
				return 9;
			}
			
		case "mp_fuel2":
		case "mp_invasion":
		case "mp_derail":
		case "mp_underground":
			if ( level.teambased )
			{
				return 16;
			}
			else
			{
				return 10;
			}
			
		default:
			return 8;
	}
}

/*
	Matches a num to a char
*/
keyCodeToString( a )
{
	b = "";
	
	switch ( a )
	{
		case 0:
			b = "a";
			break;
			
		case 1:
			b = "b";
			break;
			
		case 2:
			b = "c";
			break;
			
		case 3:
			b = "d";
			break;
			
		case 4:
			b = "e";
			break;
			
		case 5:
			b = "f";
			break;
			
		case 6:
			b = "g";
			break;
			
		case 7:
			b = "h";
			break;
			
		case 8:
			b = "i";
			break;
			
		case 9:
			b = "j";
			break;
			
		case 10:
			b = "k";
			break;
			
		case 11:
			b = "l";
			break;
			
		case 12:
			b = "m";
			break;
			
		case 13:
			b = "n";
			break;
			
		case 14:
			b = "o";
			break;
			
		case 15:
			b = "p";
			break;
			
		case 16:
			b = "q";
			break;
			
		case 17:
			b = "r";
			break;
			
		case 18:
			b = "s";
			break;
			
		case 19:
			b = "t";
			break;
			
		case 20:
			b = "u";
			break;
			
		case 21:
			b = "v";
			break;
			
		case 22:
			b = "w";
			break;
			
		case 23:
			b = "x";
			break;
			
		case 24:
			b = "y";
			break;
			
		case 25:
			b = "z";
			break;
			
		case 26:
			b = ".";
			break;
			
		case 27:
			b = " ";
			break;
	}
	
	return b;
}

/*
	Returns an array of all the bots in the game.
*/
getBotArray()
{
	result = [];
	playercount = level.players.size;
	
	for ( i = 0; i < playercount; i++ )
	{
		player = level.players[ i ];
		
		if ( !player is_bot() )
		{
			continue;
		}
		
		result[ result.size ] = player;
	}
	
	return result;
}

/*
	We return a balanced KDTree from the waypoints.
*/
WaypointsToKDTree()
{
	kdTree = KDTree();
	
	kdTree _WaypointsToKDTree( level.waypoints, 0 );
	
	return kdTree;
}

/*
	Recurive function. We construct a balanced KD tree by sorting the waypoints using heap sort.
*/
_WaypointsToKDTree( waypoints, dem )
{
	if ( !waypoints.size )
	{
		return;
	}
	
	callbacksort = undefined;
	
	switch ( dem )
	{
		case 0:
			callbacksort = ::HeapSortCoordX;
			break;
			
		case 1:
			callbacksort = ::HeapSortCoordY;
			break;
			
		case 2:
			callbacksort = ::HeapSortCoordZ;
			break;
	}
	
	heap = NewHeap( callbacksort );
	
	for ( i = 0; i < waypoints.size; i++ )
	{
		heap HeapInsert( waypoints[ i ] );
	}
	
	sorted = [];
	
	while ( heap.data.size )
	{
		sorted[ sorted.size ] = heap.data[ 0 ];
		heap HeapRemove();
	}
	
	median = int( sorted.size / 2 ); // use divide and conq
	
	left = [];
	right = [];
	
	for ( i = 0; i < sorted.size; i++ )
	{
		if ( i < median )
		{
			right[ right.size ] = sorted[ i ];
		}
		else if ( i > median )
		{
			left[ left.size ] = sorted[ i ];
		}
	}
	
	self KDTreeInsert( sorted[ median ] );
	
	_WaypointsToKDTree( left, ( dem + 1 ) % 3 );
	
	_WaypointsToKDTree( right, ( dem + 1 ) % 3 );
}

/*
	Returns a new list.
*/
List()
{
	list = spawnstruct();
	list.count = 0;
	list.data = [];
	
	return list;
}

/*
	Adds a new thing to the list.
*/
ListAdd( thing )
{
	self.data[ self.count ] = thing;
	
	self.count++;
}

/*
	Adds to the start of the list.
*/
ListAddFirst( thing )
{
	for ( i = self.count - 1; i >= 0; i-- )
	{
		self.data[ i + 1 ] = self.data[ i ];
	}
	
	self.data[ 0 ] = thing;
	self.count++;
}

/*
	Removes the thing from the list.
*/
ListRemove( thing )
{
	for ( i = 0; i < self.count; i++ )
	{
		if ( self.data[ i ] == thing )
		{
			while ( i < self.count - 1 )
			{
				self.data[ i ] = self.data[ i + 1 ];
				i++;
			}
			
			self.data[ i ] = undefined;
			self.count--;
			break;
		}
	}
}

/*
	Returns a new KDTree.
*/
KDTree()
{
	kdTree = spawnstruct();
	kdTree.root = undefined;
	kdTree.count = 0;
	
	return kdTree;
}

/*
	Called on a KDTree. Will insert the object into the KDTree.
*/
KDTreeInsert( data ) // as long as what you insert has a .origin attru, it will work.
{
	self.root = self _KDTreeInsert( self.root, data, 0, -2147483647, -2147483647, -2147483647, 2147483647, 2147483647, 2147483647 );
}

/*
	Recurive function that insert the object into the KDTree.
*/
_KDTreeInsert( node, data, dem, x0, y0, z0, x1, y1, z1 )
{
	if ( !isdefined( node ) )
	{
		r = spawnstruct();
		r.data = data;
		r.left = undefined;
		r.right = undefined;
		r.x0 = x0;
		r.x1 = x1;
		r.y0 = y0;
		r.y1 = y1;
		r.z0 = z0;
		r.z1 = z1;
		
		self.count++;
		
		return r;
	}
	
	switch ( dem )
	{
		case 0:
			if ( data.origin[ 0 ] < node.data.origin[ 0 ] )
			{
				node.left = self _KDTreeInsert( node.left, data, 1, x0, y0, z0, node.data.origin[ 0 ], y1, z1 );
			}
			else
			{
				node.right = self _KDTreeInsert( node.right, data, 1, node.data.origin[ 0 ], y0, z0, x1, y1, z1 );
			}
			
			break;
			
		case 1:
			if ( data.origin[ 1 ] < node.data.origin[ 1 ] )
			{
				node.left = self _KDTreeInsert( node.left, data, 2, x0, y0, z0, x1, node.data.origin[ 1 ], z1 );
			}
			else
			{
				node.right = self _KDTreeInsert( node.right, data, 2, x0, node.data.origin[ 1 ], z0, x1, y1, z1 );
			}
			
			break;
			
		case 2:
			if ( data.origin[ 2 ] < node.data.origin[ 2 ] )
			{
				node.left = self _KDTreeInsert( node.left, data, 0, x0, y0, z0, x1, y1, node.data.origin[ 2 ] );
			}
			else
			{
				node.right = self _KDTreeInsert( node.right, data, 0, x0, y0, node.data.origin[ 2 ], x1, y1, z1 );
			}
			
			break;
	}
	
	return node;
}

/*
	Called on a KDTree, will return the nearest object to the given origin.
*/
KDTreeNearest( origin )
{
	if ( !isdefined( self.root ) )
	{
		return undefined;
	}
	
	return self _KDTreeNearest( self.root, origin, self.root.data, distancesquared( self.root.data.origin, origin ), 0 );
}

/*
	Recurive function that will retrieve the closest object to the query.
*/
_KDTreeNearest( node, point, closest, closestdist, dem )
{
	if ( !isdefined( node ) )
	{
		return closest;
	}
	
	thisDis = distancesquared( node.data.origin, point );
	
	if ( thisDis < closestdist )
	{
		closestdist = thisDis;
		closest = node.data;
	}
	
	if ( node Rectdistancesquared( point ) < closestdist )
	{
		near = node.left;
		far = node.right;
		
		if ( point[ dem ] > node.data.origin[ dem ] )
		{
			near = node.right;
			far = node.left;
		}
		
		closest = self _KDTreeNearest( near, point, closest, closestdist, ( dem + 1 ) % 3 );
		
		closest = self _KDTreeNearest( far, point, closest, distancesquared( closest.origin, point ), ( dem + 1 ) % 3 );
	}
	
	return closest;
}

/*
	Called on a rectangle, returns the distance from origin to the rectangle.
*/
Rectdistancesquared( origin )
{
	dx = 0;
	dy = 0;
	dz = 0;
	
	if ( origin[ 0 ] < self.x0 )
	{
		dx = origin[ 0 ] - self.x0;
	}
	else if ( origin[ 0 ] > self.x1 )
	{
		dx = origin[ 0 ] - self.x1;
	}
	
	if ( origin[ 1 ] < self.y0 )
	{
		dy = origin[ 1 ] - self.y0;
	}
	else if ( origin[ 1 ] > self.y1 )
	{
		dy = origin[ 1 ] - self.y1;
	}
	
	
	if ( origin[ 2 ] < self.z0 )
	{
		dz = origin[ 2 ] - self.z0;
	}
	else if ( origin[ 2 ] > self.z1 )
	{
		dz = origin[ 2 ] - self.z1;
	}
	
	return dx * dx + dy * dy + dz * dz;
}

/*
	Does the extra check when adding bots
*/
doExtraCheck()
{
	maps\mp\bots\_bot_internal::checkTheBots();
}

/*
	A heap invarient comparitor, used for objects, objects with a higher X coord will be first in the heap.
*/
HeapSortCoordX( item, item2 )
{
	return item.origin[ 0 ] > item2.origin[ 0 ];
}

/*
	A heap invarient comparitor, used for objects, objects with a higher Y coord will be first in the heap.
*/
HeapSortCoordY( item, item2 )
{
	return item.origin[ 1 ] > item2.origin[ 1 ];
}

/*
	A heap invarient comparitor, used for objects, objects with a higher Z coord will be first in the heap.
*/
HeapSortCoordZ( item, item2 )
{
	return item.origin[ 2 ] > item2.origin[ 2 ];
}

/*
	A heap invarient comparitor, used for numbers, numbers with the highest number will be first in the heap.
*/
Heap( item, item2 )
{
	return item > item2;
}

/*
	A heap invarient comparitor, used for numbers, numbers with the lowest number will be first in the heap.
*/
ReverseHeap( item, item2 )
{
	return item < item2;
}

/*
	A heap invarient comparitor, used for traces. Wanting the trace with the largest length first in the heap.
*/
HeapTraceFraction( item, item2 )
{
	return item[ "fraction" ] > item2[ "fraction" ];
}

/*
	Returns a new heap.
*/
NewHeap( compare )
{
	heap_node = spawnstruct();
	heap_node.data = [];
	heap_node.compare = compare;
	
	return heap_node;
}

/*
	Inserts the item into the heap. Called on a heap.
*/
HeapInsert( item )
{
	insert = self.data.size;
	self.data[ insert ] = item;
	
	current = insert + 1;
	
	while ( current > 1 )
	{
		last = current;
		current = int( current / 2 );
		
		if ( ![[ self.compare ]]( item, self.data[ current - 1 ] ) )
		{
			break;
		}
		
		self.data[ last - 1 ] = self.data[ current - 1 ];
		self.data[ current - 1 ] = item;
	}
}

/*
	Helper function to determine what is the next child of the bst.
*/
_HeapNextChild( node, hsize )
{
	left = node * 2;
	right = left + 1;
	
	if ( left > hsize )
	{
		return -1;
	}
	
	if ( right > hsize )
	{
		return left;
	}
	
	if ( [[ self.compare ]]( self.data[ left - 1 ], self.data[ right - 1 ] ) )
	{
		return left;
	}
	else
	{
		return right;
	}
}

/*
	Removes an item from the heap. Called on a heap.
*/
HeapRemove()
{
	remove = self.data.size;
	
	if ( !remove )
	{
		return remove;
	}
	
	move = self.data[ remove - 1 ];
	self.data[ 0 ] = move;
	self.data[ remove - 1 ] = undefined;
	remove--;
	
	if ( !remove )
	{
		return remove;
	}
	
	last = 1;
	next = self _HeapNextChild( 1, remove );
	
	while ( next != -1 )
	{
		if ( [[ self.compare ]]( move, self.data[ next - 1 ] ) )
		{
			break;
		}
		
		self.data[ last - 1 ] = self.data[ next - 1 ];
		self.data[ next - 1 ] = move;
		
		last = next;
		next = self _HeapNextChild( next, remove );
	}
	
	return remove;
}

/*
	A heap invarient comparitor, used for the astar's nodes, wanting the node with the lowest f to be first in the heap.
*/
ReverseHeapAStar( item, item2 )
{
	return item.f < item2.f;
}

/*
	Restores heap order after an existing AStar node receives a lower cost.
*/
HeapDecreaseAStar( index )
{
	for ( i = 0; i < self.data.size; i++ )
	{
		if ( self.data[ i ].index == index )
		{
			item = self.data[ i ];
			current = i + 1;
			while ( current > 1 )
			{
				parent = int( current / 2 );
				if ( item.f >= self.data[ parent - 1 ].f )
				{
					break;
				}
				self.data[ current - 1 ] = self.data[ parent - 1 ];
				self.data[ parent - 1 ] = item;
				current = parent;
			}
			return;
		}
	}
}

/*
	Removes the waypoint usage
*/
RemoveWaypointUsage( wp, team )
{
	if ( !isdefined( level.waypointusage ) )
	{
		return;
	}
	
	wpstr = wp + "";
	
	if ( !isdefined( level.waypointusage[ team ][ wpstr ] ) )
	{
		return;
	}
	
	level.waypointusage[ team ][ wpstr ]--;
	
	if ( level.waypointusage[ team ][ wpstr ] <= 0 )
	{
		level.waypointusage[ team ][ wpstr ] = undefined;
	}
}

/*
	Will linearly search for the nearest waypoint to pos that has a direct line of sight.
*/
getNearestWaypointWithSight( pos )
{
	candidate = undefined;
	dist = 2147483647;
	
	for ( i = level.waypoints.size - 1; i >= 0; i-- )
	{
		curdis = distancesquared( level.waypoints[ i ].origin, pos );
		
		if ( curdis > dist )
		{
			continue;
		}
		
		if ( !bullettracepassed( pos + ( 0, 0, 15 ), level.waypoints[ i ].origin + ( 0, 0, 15 ), false, undefined ) )
		{
			continue;
		}
		
		dist = curdis;
		candidate = i;
	}
	
	return candidate;
}

/*
	Will linearly search for the nearest waypoint
*/
getNearestWaypoint( pos )
{
	candidate = undefined;
	dist = 2147483647;
	
	for ( i = level.waypoints.size - 1; i >= 0; i-- )
	{
		curdis = distancesquared( level.waypoints[ i ].origin, pos );
		
		if ( curdis > dist )
		{
			continue;
		}
		
		dist = curdis;
		candidate = i;
	}
	
	return candidate;
}

/*
	Modified Pezbot astar search.
	This makes use of sets for quick look up and a heap for a priority queue instead of simple lists which require to linearly search for elements everytime.
	It is also modified to make paths with bots already on more expensive and will try a less congested path first. Thus spliting up the bots onto more paths instead of just one (the smallest).
*/
AStarSearch( start, goal, team, greedy_path, failedEdges )
{
	diag = getdvarint( "bots_perf_diag" );
	expanded = 0;
	edgePenalty = getdvarint( "bots_nav_penalty_cost" );
	if ( edgePenalty < 1 || edgePenalty > 50 )
	{
		edgePenalty = 12;
	}
	learnedInfluence = 0;
	if ( getdvarint( "bots_learned_routes" ) && isdefined( level.learnedRoutes ) && !greedy_path )
	{
		learnedInfluence = getdvarint( "bots_learned_influence" );
		if ( learnedInfluence < 0 || learnedInfluence > 50 )
		{
			learnedInfluence = 0;
		}
	}
	open = NewHeap( ::ReverseHeapAStar ); // heap
	openset = []; // set for quick lookup
	closed = []; // set for quick lookup
	
	
	startWp = getNearestWaypoint( start );
	
	if ( !isdefined( startWp ) )
	{
		if ( diag )
			performanceAStarRecord( expanded, true );
		return [];
	}
	
	_startwp = undefined;
	
	if ( !bullettracepassed( start + ( 0, 0, 15 ), level.waypoints[ startWp ].origin + ( 0, 0, 15 ), false, undefined ) )
	{
		_startwp = getNearestWaypointWithSight( start );
	}
	
	if ( isdefined( _startwp ) )
	{
		startWp = _startwp;
	}
	
	
	goalWp = getNearestWaypoint( goal );
	
	if ( !isdefined( goalWp ) )
	{
		if ( diag )
			performanceAStarRecord( expanded, true );
		return [];
	}
	
	_goalwp = undefined;
	
	if ( !bullettracepassed( goal + ( 0, 0, 15 ), level.waypoints[ goalWp ].origin + ( 0, 0, 15 ), false, undefined ) )
	{
		_goalwp = getNearestWaypointWithSight( goal );
	}
	
	if ( isdefined( _goalwp ) )
	{
		goalWp = _goalwp;
	}
	
	
	goalOrigin = level.waypoints[ goalWp ].origin;
	hasFailures = isdefined( failedEdges ) && failedEdges.size > 0;
	node = spawnstruct();
	node.g = 0; // path dist so far
	node.h = distancesquared( level.waypoints[ startWp ].origin, goalOrigin ); // herustic, distance to goal for path finding
	node.f = node.h + node.g; // combine path dist and heru, use reverse heap to sort the priority queue by this attru
	node.index = startWp;
	node.parent = undefined; // we are start, so we have no parent
	
	// push node onto queue
	openset[ node.index + "" ] = node;
	open HeapInsert( node );
	
	expansionLimit = level.waypoints.size * 8 + 1000;
	// Bound non-yielding searches even when diagnostics are disabled.
	while ( open.data.size )
	{
		if ( expanded >= expansionLimit )
		{
			BotDiag( "ASTARFAIL", "reason=expansions;map=" + getdvar( "mapname" ) );
			if ( diag )
				performanceAStarRecord( expanded, true );
			return [];
		}
		expanded++;
		// pop bestnode from queue
		bestNode = open.data[ 0 ];
		open HeapRemove();
		bestNodeStr = bestNode.index + "";
		openset[ bestNodeStr ] = undefined;
		wp = level.waypoints[ bestNode.index ];
		
		// check if we made it to the goal
		if ( bestNode.index == goalWp )
		{
			path = [];
			
			while ( isdefined( bestNode ) )
			{
				if ( path.size >= level.waypoints.size )
				{
					BotDiag( "ASTARFAIL", "reason=parentchain;map=" + getdvar( "mapname" ) );
					if ( diag )
						performanceAStarRecord( expanded, true );
					return [];
				}
				path[ path.size ] = bestNode.index;
				bestNode = bestNode.parent;
			}
			// Only account for a path after successful reconstruction.
			if ( isdefined( team ) && isdefined( level.waypointusage ) )
			{
				for ( j = 0; j < path.size; j++ )
				{
					key = path[ j ] + "";
					if ( !isdefined( level.waypointusage[ team ][ key ] ) )
						level.waypointusage[ team ][ key ] = 0;
					level.waypointusage[ team ][ key ]++;
				}
			}

			if ( diag )
				performanceAStarRecord( expanded, false );
			return path;
		}
		
		// for each child of bestnode
		for ( i = wp.children.size - 1; i >= 0; i-- )
		{
			child = wp.children[ i ];
			childStr = child + "";
			if ( child < 0 || child >= level.waypoints.size || !isdefined( level.waypoints[ child ] ) )
			{
				continue;
			}
			childWp = level.waypoints[ child ];
			
			penalty = 1;
			
			if ( !greedy_path && isdefined( team ) && isdefined( level.waypointusage ) )
			{
				temppen = 1;
				
				if ( isdefined( level.waypointusage[ team ][ childStr ] ) )
				{
					temppen = level.waypointusage[ team ][ childStr ]; // consider how many bots are taking this path
				}
				
				if ( temppen > 1 )
				{
					penalty = temppen;
				}
			}
			
			// have certain types of nodes more expensive
			if ( childWp.type == "climb" || childWp.type == "prone" )
			{
				penalty += 4;
			}
			
			// Temporarily discourage a directed edge that this bot failed to traverse.
			if ( hasFailures && isdefined( failedEdges[ bestNode.index + ":" + child ] ) )
			{
				penalty += edgePenalty;
			}
			
			if ( learnedInfluence > 0 && isdefined( level.learnedRoutes[ bestNode.index + ":" + child ] ) )
			{
				penalty += level.learnedRoutes[ bestNode.index + ":" + child ] * learnedInfluence / 10000.0;
			}

			// calc the total path we have took
			newg = bestNode.g + distancesquared( wp.origin, childWp.origin ) * penalty; // bots on same team's path are more expensive
			
			// check if this child is in open or close with a g value less than newg
			inopen = isdefined( openset[ childStr ] );
			
			if ( inopen && openset[ childStr ].g <= newg )
			{
				continue;
			}
			
			inclosed = isdefined( closed[ childStr ] );
			
			if ( inclosed && closed[ childStr ].g <= newg )
			{
				continue;
			}
			
			node = undefined;
			
			if ( inopen )
			{
				node = openset[ childStr ];
			}
			else if ( inclosed )
			{
				node = closed[ childStr ];
			}
			else
			{
				node = spawnstruct();
			}
			
			node.parent = bestNode;
			node.g = newg;
			node.h = distancesquared( childWp.origin, goalOrigin );
			node.f = node.g + node.h;
			node.index = child;
			
			// check if in closed, remove it
			if ( inclosed )
			{
				closed[ childStr ] = undefined;
			}
			
			// check if not in open, add it
			if ( !inopen )
			{
				open HeapInsert( node );
				openset[ childStr ] = node;
			}
			else
			{
				open HeapDecreaseAStar( child );
			}
		}
		
		// done with children, push onto closed
		closed[ bestNodeStr ] = bestNode;
	}
	
	if ( diag )
		performanceAStarRecord( expanded, true );
	return [];
}

/* Aggregate only; no per-search logs or retained paths. */
performanceAStarRecord( expanded, empty )
{
	if ( !isdefined( level.bw_perf_astar_count ) )
	{
		level.bw_perf_astar_count = 0;
		level.bw_perf_astar_empty = 0;
		level.bw_perf_astar_nodes = 0;
		level.bw_perf_astar_max = 0;
	}
	level.bw_perf_astar_count++;
	if ( empty )
		level.bw_perf_astar_empty++;
	level.bw_perf_astar_nodes += expanded;
	if ( expanded > level.bw_perf_astar_max )
		level.bw_perf_astar_max = expanded;
}

/*
	Taken from t5 gsc.
	Returns an array of number's average.
*/
array_average( array )
{
	assert( array.size > 0 );
	total = 0;
	
	for ( i = 0; i < array.size; i++ )
	{
		total += array[ i ];
	}
	
	return ( total / array.size );
}

/*
	Taken from t5 gsc.
	Returns an array of number's standard deviation.
*/
array_std_deviation( array, mean )
{
	assert( array.size > 0 );
	tmp = [];
	
	for ( i = 0; i < array.size; i++ )
	{
		tmp[ i ] = ( array[ i ] - mean ) * ( array[ i ] - mean );
	}
	
	total = 0;
	
	for ( i = 0; i < tmp.size; i++ )
	{
		total = total + tmp[ i ];
	}
	
	return sqrt( total / array.size );
}

/*
	Taken from t5 gsc.
	Will produce a random number between lower_bound and upper_bound but with a bell curve distribution (more likely to be close to the mean).
*/
random_normal_distribution( mean, std_deviation, lower_bound, upper_bound )
{
	x1 = 0;
	x2 = 0;
	w = 1;
	y1 = 0;
	
	while ( w >= 1 )
	{
		x1 = 2 * randomfloatrange( 0, 1 ) - 1;
		x2 = 2 * randomfloatrange( 0, 1 ) - 1;
		w = x1 * x1 + x2 * x2;
	}
	
	w = sqrt( ( -2.0 * log( w ) ) / w );
	y1 = x1 * w;
	number = mean + y1 * std_deviation;
	
	if ( isdefined( lower_bound ) && number < lower_bound )
	{
		number = lower_bound;
	}
	
	if ( isdefined( upper_bound ) && number > upper_bound )
	{
		number = upper_bound;
	}
	
	return ( number );
}

/*
	Patches the plant sites so it exposes the defuseObject
*/
onUsePlantObjectFix( player )
{
	// planted the bomb
	if ( !self maps\mp\gametypes\_gameobjects::isfriendlyteam( player.pers[ "team" ] ) )
	{
		level thread bombPlantedFix( self, player );
		// player logstring( "bomb planted: " + self.label );
		
		// disable all bomb zones except this one
		for ( index = 0; index < level.bombzones.size; index++ )
		{
			if ( level.bombzones[ index ] == self )
			{
				continue;
			}
			
			level.bombzones[ index ] maps\mp\gametypes\_gameobjects::disableobject();
		}
		
		player playsound( "mp_bomb_plant" );
		player notify ( "bomb_planted" );
		
		// if ( !level.hardcoremode )
		//	iprintln( &"MP_EXPLOSIVES_PLANTED_BY", player );
		
		leaderdialog( "bomb_planted" );
		
		level thread teamplayercardsplash( "callout_bombplanted", player );
		
		level.bombowner = player;
		player thread maps\mp\gametypes\_hud_message::splashnotify( "plant", maps\mp\gametypes\_rank::getscoreinfovalue( "plant" ) );
		player thread maps\mp\gametypes\_rank::giverankxp( "plant" );
		player.bombplantedtime = gettime();
		maps\mp\gametypes\_gamescore::giveplayerscore( "plant", player );
		player incplayerstat( "bombsplanted", 1 );
		player thread maps\mp\_matchdata::loggameevent( "plant", player.origin );
	}
}

/*
	Patches the plant sites so it exposes the defuseObject
*/
bombPlantedFix( destroyedObj, player )
{
	maps\mp\gametypes\_gamelogic::pausetimer();
	level.bombplanted = true;
	
	destroyedObj.visuals[ 0 ] thread maps\mp\gametypes\_gamelogic::playtickingsound();
	level.tickingobject = destroyedObj.visuals[ 0 ];
	
	level.timelimitoverride = true;
	setgameendtime( int( gettime() + ( level.bombtimer * 1000 ) ) );
	setdvar( "ui_bomb_timer", 1 );
	
	if ( !level.multibomb )
	{
		level.sdbomb maps\mp\gametypes\_gameobjects::allowcarry( "none" );
		level.sdbomb maps\mp\gametypes\_gameobjects::setvisibleteam( "none" );
		level.sdbomb maps\mp\gametypes\_gameobjects::setdropped();
		level.sdbombmodel = level.sdbomb.visuals[ 0 ];
	}
	else
	{
		for ( index = 0; index < level.players.size; index++ )
		{
			if ( isdefined( level.players[ index ].carryicon ) )
			{
				level.players[ index ].carryicon destroyelem();
			}
		}
		
		trace = bullettrace( player.origin + ( 0, 0, 20 ), player.origin - ( 0, 0, 2000 ), false, player );
		
		tempAngle = randomfloat( 360 );
		forward = ( cos( tempAngle ), sin( tempAngle ), 0 );
		forward = vectornormalize( forward - vector_multiply( trace[ "normal" ], vectordot( forward, trace[ "normal" ] ) ) );
		dropAngles = vectortoangles( forward );
		
		level.sdbombmodel = spawn( "script_model", trace[ "position" ] );
		level.sdbombmodel.angles = dropAngles;
		level.sdbombmodel setmodel( "prop_suitcase_bomb" );
	}
	
	destroyedObj maps\mp\gametypes\_gameobjects::allowuse( "none" );
	destroyedObj maps\mp\gametypes\_gameobjects::setvisibleteam( "none" );
	/*
	    destroyedObj maps\mp\gametypes\_gameobjects::set2dicon( "friendly", undefined );
	    destroyedObj maps\mp\gametypes\_gameobjects::set2dicon( "enemy", undefined );
	    destroyedObj maps\mp\gametypes\_gameobjects::set3dicon( "friendly", undefined );
	    destroyedObj maps\mp\gametypes\_gameobjects::set3dicon( "enemy", undefined );
	*/
	label = destroyedObj maps\mp\gametypes\_gameobjects::getlabel();
	
	// create a new object to defuse with.
	trigger = destroyedObj.bombdefusetrig;
	trigger.origin = level.sdbombmodel.origin;
	visuals = [];
	defuseObject = maps\mp\gametypes\_gameobjects::createuseobject( game[ "defenders" ], trigger, visuals, ( 0, 0, 32 ) );
	defuseObject maps\mp\gametypes\_gameobjects::allowuse( "friendly" );
	defuseObject maps\mp\gametypes\_gameobjects::setusetime( level.defusetime );
	defuseObject maps\mp\gametypes\_gameobjects::setusetext( &"MP_DEFUSING_EXPLOSIVE" );
	defuseObject maps\mp\gametypes\_gameobjects::setusehinttext( &"PLATFORM_HOLD_TO_DEFUSE_EXPLOSIVES" );
	defuseObject maps\mp\gametypes\_gameobjects::setvisibleteam( "any" );
	defuseObject maps\mp\gametypes\_gameobjects::set2dicon( "friendly", "waypoint_defuse" + label );
	defuseObject maps\mp\gametypes\_gameobjects::set2dicon( "enemy", "waypoint_defend" + label );
	defuseObject maps\mp\gametypes\_gameobjects::set3dicon( "friendly", "waypoint_defuse" + label );
	defuseObject maps\mp\gametypes\_gameobjects::set3dicon( "enemy", "waypoint_defend" + label );
	defuseObject.label = label;
	defuseObject.onbeginuse = maps\mp\gametypes\sd::onbeginuse;
	defuseObject.onenduse = maps\mp\gametypes\sd::onenduse;
	defuseObject.onuse = maps\mp\gametypes\sd::onusedefuseobject;
	defuseObject.useweapon = "briefcase_bomb_defuse_mp";
	
	level.defuseobject = defuseObject;
	
	maps\mp\gametypes\sd::bombtimerwait();
	setdvar( "ui_bomb_timer", 0 );
	
	destroyedObj.visuals[ 0 ] maps\mp\gametypes\_gamelogic::stoptickingsound();
	
	if ( level.gameended || level.bombdefused )
	{
		return;
	}
	
	level.bombexploded = true;
	
	explosionOrigin = level.sdbombmodel.origin;
	level.sdbombmodel hide();
	
	if ( isdefined( player ) )
	{
		destroyedObj.visuals[ 0 ] radiusdamage( explosionOrigin, 512, 200, 20, player );
		player incplayerstat( "targetsdestroyed", 1 );
	}
	else
	{
		destroyedObj.visuals[ 0 ] radiusdamage( explosionOrigin, 512, 200, 20 );
	}
	
	rot = randomfloat( 360 );
	explosionEffect = spawnfx( level._effect[ "bombexplosion" ], explosionOrigin + ( 0, 0, 50 ), ( 0, 0, 1 ), ( cos( rot ), sin( rot ), 0 ) );
	triggerfx( explosionEffect );
	
	playrumbleonposition( "grenade_rumble", explosionOrigin );
	earthquake( 0.75, 2.0, explosionOrigin, 2000 );
	
	thread playsoundinspace( "exp_suitcase_bomb_main", explosionOrigin );
	
	if ( isdefined( destroyedObj.exploderindex ) )
	{
		exploder( destroyedObj.exploderindex );
	}
	
	for ( index = 0; index < level.bombzones.size; index++ )
	{
		level.bombzones[ index ] maps\mp\gametypes\_gameobjects::disableobject();
	}
	
	defuseObject maps\mp\gametypes\_gameobjects::disableobject();
	
	setgameendtime( 0 );
	
	wait 3;
	
	maps\mp\gametypes\sd::sd_endgame( game[ "attackers" ], game[ "strings" ][ "target_destroyed" ] );
}


/*
	Patches giveLoadout so that it doesn't use IsItemUnlocked
*/
botGiveLoadout( team, class, allowCopycat )
{
	self endon( "death" );
	
	self takeallweapons();
	
	primaryIndex = 0;
	
	// initialize specialty array
	self.specialty = [];
	
	if ( !isdefined( allowCopycat ) )
	{
		allowCopycat = true;
	}
	
	primaryWeapon = undefined;
	
	if ( isdefined( self.pers[ "copyCatLoadout" ] ) && self.pers[ "copyCatLoadout" ][ "inUse" ] && allowCopycat )
	{
		self maps\mp\gametypes\_class::setclass( "copycat" );
		self.class_num = maps\mp\gametypes\_class::getclassindex( "copycat" );
		
		clonedLoadout = self.pers[ "copyCatLoadout" ];
		
		loadoutPrimary = clonedLoadout[ "loadoutPrimary" ];
		loadoutPrimaryAttachment = clonedLoadout[ "loadoutPrimaryAttachment" ];
		loadoutPrimaryAttachment2 = clonedLoadout[ "loadoutPrimaryAttachment2" ] ;
		loadoutPrimaryCamo = clonedLoadout[ "loadoutPrimaryCamo" ];
		loadoutSecondary = clonedLoadout[ "loadoutSecondary" ];
		loadoutSecondaryAttachment = clonedLoadout[ "loadoutSecondaryAttachment" ];
		loadoutSecondaryAttachment2 = clonedLoadout[ "loadoutSecondaryAttachment2" ];
		loadoutSecondaryCamo = clonedLoadout[ "loadoutSecondaryCamo" ];
		loadoutEquipment = clonedLoadout[ "loadoutEquipment" ];
		loadoutPerk1 = clonedLoadout[ "loadoutPerk1" ];
		loadoutPerk2 = clonedLoadout[ "loadoutPerk2" ];
		loadoutPerk3 = clonedLoadout[ "loadoutPerk3" ];
		loadoutOffhand = clonedLoadout[ "loadoutOffhand" ];
		loadoutDeathStreak = "specialty_copycat";
	}
	else if ( issubstr( class, "custom" ) )
	{
		class_num = maps\mp\gametypes\_class::getclassindex( class );
		self.class_num = class_num;
		
		loadoutPrimary = maps\mp\gametypes\_class::cac_getweapon( class_num, 0 );
		loadoutPrimaryAttachment = maps\mp\gametypes\_class::cac_getweaponattachment( class_num, 0 );
		loadoutPrimaryAttachment2 = maps\mp\gametypes\_class::cac_getweaponattachmenttwo( class_num, 0 );
		loadoutPrimaryCamo = maps\mp\gametypes\_class::cac_getweaponcamo( class_num, 0 );
		loadoutSecondaryCamo = maps\mp\gametypes\_class::cac_getweaponcamo( class_num, 1 );
		loadoutSecondary = maps\mp\gametypes\_class::cac_getweapon( class_num, 1 );
		loadoutSecondaryAttachment = maps\mp\gametypes\_class::cac_getweaponattachment( class_num, 1 );
		loadoutSecondaryAttachment2 = maps\mp\gametypes\_class::cac_getweaponattachmenttwo( class_num, 1 );
		loadoutSecondaryCamo = maps\mp\gametypes\_class::cac_getweaponcamo( class_num, 1 );
		loadoutEquipment = maps\mp\gametypes\_class::cac_getperk( class_num, 0 );
		loadoutPerk1 = maps\mp\gametypes\_class::cac_getperk( class_num, 1 );
		loadoutPerk2 = maps\mp\gametypes\_class::cac_getperk( class_num, 2 );
		loadoutPerk3 = maps\mp\gametypes\_class::cac_getperk( class_num, 3 );
		loadoutOffhand = maps\mp\gametypes\_class::cac_getoffhand( class_num );
		loadoutDeathStreak = maps\mp\gametypes\_class::cac_getdeathstreak( class_num );
	}
	else
	{
		class_num = maps\mp\gametypes\_class::getclassindex( class );
		self.class_num = class_num;
		
		loadoutPrimary = maps\mp\gametypes\_class::table_getweapon( level.classtablename, class_num, 0 );
		loadoutPrimaryAttachment = maps\mp\gametypes\_class::table_getweaponattachment( level.classtablename, class_num, 0, 0 );
		loadoutPrimaryAttachment2 = maps\mp\gametypes\_class::table_getweaponattachment( level.classtablename, class_num, 0, 1 );
		loadoutPrimaryCamo = maps\mp\gametypes\_class::table_getweaponcamo( level.classtablename, class_num, 0 );
		loadoutSecondaryCamo = maps\mp\gametypes\_class::table_getweaponcamo( level.classtablename, class_num, 1 );
		loadoutSecondary = maps\mp\gametypes\_class::table_getweapon( level.classtablename, class_num, 1 );
		loadoutSecondaryAttachment = maps\mp\gametypes\_class::table_getweaponattachment( level.classtablename, class_num, 1, 0 );
		loadoutSecondaryAttachment2 = maps\mp\gametypes\_class::table_getweaponattachment( level.classtablename, class_num, 1, 1 );;
		loadoutSecondaryCamo = maps\mp\gametypes\_class::table_getweaponcamo( level.classtablename, class_num, 1 );
		loadoutEquipment = maps\mp\gametypes\_class::table_getequipment( level.classtablename, class_num, 0 );
		loadoutPerk1 = maps\mp\gametypes\_class::table_getperk( level.classtablename, class_num, 1 );
		loadoutPerk2 = maps\mp\gametypes\_class::table_getperk( level.classtablename, class_num, 2 );
		loadoutPerk3 = maps\mp\gametypes\_class::table_getperk( level.classtablename, class_num, 3 );
		loadoutOffhand = maps\mp\gametypes\_class::table_getoffhand( level.classtablename, class_num );
		loadoutDeathStreak = maps\mp\gametypes\_class::table_getdeathstreak( level.classtablename, class_num );
	}
	
	if ( loadoutPerk1 != "specialty_bling" )
	{
		loadoutPrimaryAttachment2 = "none";
		loadoutSecondaryAttachment2 = "none";
	}
	
	if ( loadoutPerk1 != "specialty_onemanarmy" && loadoutSecondary == "onemanarmy" )
	{
		loadoutSecondary = maps\mp\gametypes\_class::table_getweapon( level.classtablename, 10, 1 );
	}
	
	// loadoutSecondaryCamo = "none";
	
	// stop default class op'ness
	allowOp = ( getdvarint( "bots_loadout_allow_op" ) >= 1 );
	
	if ( !allowOp )
	{
		loadoutDeathStreak = "specialty_null";
		
		if ( loadoutPrimary == "riotshield" )
		{
			loadoutPrimary = "m4";
		}
		
		if ( loadoutSecondary == "at4" )
		{
			loadoutSecondary = "usp";
		}
		
		if ( loadoutPrimaryAttachment == "gl" )
		{
			loadoutPrimaryAttachment = "none";
		}
		
		if ( loadoutPerk2 == "specialty_coldblooded" )
		{
			loadoutPerk2 = "specialty_null";
		}
		
		if ( loadoutPerk3 == "specialty_localjammer" )
		{
			loadoutPerk3 = "specialty_null";
		}
	}
	
	
	if ( level.killstreakrewards )
	{
		if ( getdvarint( "scr_classic" ) == 1 )
		{
			loadoutKillstreak1 = "uav";
			loadoutKillstreak2 = "precision_airstrike";
			loadoutKillstreak3 = "helicopter";
		}
		else
		{
			loadoutKillstreak1 = self getplayerdata( "killstreaks", 0 );
			loadoutKillstreak2 = self getplayerdata( "killstreaks", 1 );
			loadoutKillstreak3 = self getplayerdata( "killstreaks", 2 );
		}
	}
	else
	{
		loadoutKillstreak1 = "none";
		loadoutKillstreak2 = "none";
		loadoutKillstreak3 = "none";
	}
	
	secondaryName = maps\mp\gametypes\_class::buildweaponname( loadoutSecondary, loadoutSecondaryAttachment, loadoutSecondaryAttachment2 );
	self _giveweapon( secondaryName, int( tablelookup( "mp/camoTable.csv", 1, loadoutSecondaryCamo, 0 ) ) );
	
	self.loadoutprimarycamo = int( tablelookup( "mp/camoTable.csv", 1, loadoutPrimaryCamo, 0 ) );
	self.loadoutprimary = loadoutPrimary;
	self.loadoutsecondary = loadoutSecondary;
	self.loadoutsecondarycamo = int( tablelookup( "mp/camoTable.csv", 1, loadoutSecondaryCamo, 0 ) );
	
	self setoffhandprimaryclass( "other" );
	
	// Action Slots
	// self _setactionslot( 1, "" );
	self _setactionslot( 1, "nightvision" );
	self _setactionslot( 3, "altMode" );
	self _setactionslot( 4, "" );
	
	// Perks
	self _clearperks();
	self maps\mp\gametypes\_class::_detachall();
	
	// these special case giving pistol death have to come before
	// perk loadout to ensure player perk icons arent overwritten
	if ( level.diehardmode )
	{
		self maps\mp\perks\_perks::giveperk( "specialty_pistoldeath" );
	}
	
	// only give the deathstreak for the initial spawn for this life.
	if ( loadoutDeathStreak != "specialty_null" && ( gettime() - self.spawntime ) < 0.1 )
	{
		deathVal = int( tablelookup( "mp/perkTable.csv", 1, loadoutDeathStreak, 6 ) );
		
		if ( self botGetPerkUpgrade( loadoutPerk1 ) == "specialty_rollover" || self botGetPerkUpgrade( loadoutPerk2 ) == "specialty_rollover" || self botGetPerkUpgrade( loadoutPerk3 ) == "specialty_rollover" )
		{
			deathVal -= 1;
		}
		
		if ( self.pers[ "cur_death_streak" ] == deathVal )
		{
			self thread maps\mp\perks\_perks::giveperk( loadoutDeathStreak );
			self thread maps\mp\gametypes\_hud_message::splashnotify( loadoutDeathStreak );
		}
		else if ( self.pers[ "cur_death_streak" ] > deathVal )
		{
			self thread maps\mp\perks\_perks::giveperk( loadoutDeathStreak );
		}
	}
	
	self botLoadoutAllPerks( loadoutEquipment, loadoutPerk1, loadoutPerk2, loadoutPerk3 );
	
	self maps\mp\gametypes\_class::setkillstreaks( loadoutKillstreak1, loadoutKillstreak2, loadoutKillstreak3 );
	
	if ( self hasperk( "specialty_extraammo", true ) && getweaponclass( secondaryName ) != "weapon_projectile" )
	{
		self givemaxammo( secondaryName );
	}
	
	// Primary Weapon
	primaryName = maps\mp\gametypes\_class::buildweaponname( loadoutPrimary, loadoutPrimaryAttachment, loadoutPrimaryAttachment2 );
	self _giveweapon( primaryName, self.loadoutprimarycamo );
	
	// fix changing from a riotshield class to a riotshield class during grace period not giving a shield
	if ( primaryName == "riotshield_mp" && level.ingraceperiod )
	{
		self notify ( "weapon_change", "riotshield_mp" );
	}
	
	if ( self hasperk( "specialty_extraammo", true ) )
	{
		self givemaxammo( primaryName );
	}
	
	self setspawnweapon( primaryName );
	
	primaryTokens = strtok( primaryName, "_" );
	self.pers[ "primaryWeapon" ] = primaryTokens[ 0 ];
	
	// Primary Offhand was given by giveperk (it's your perk1)
	
	// Secondary Offhand
	offhandSecondaryWeapon = loadoutOffhand + "_mp";
	
	if ( loadoutOffhand == "flash_grenade" )
	{
		self setoffhandsecondaryclass( "flash" );
	}
	else
	{
		self setoffhandsecondaryclass( "smoke" );
	}
	
	self giveweapon( offhandSecondaryWeapon );
	
	if ( loadoutOffhand == "smoke_grenade" )
	{
		self setweaponammoclip( offhandSecondaryWeapon, 1 );
	}
	else if ( loadoutOffhand == "flash_grenade" )
	{
		self setweaponammoclip( offhandSecondaryWeapon, 2 );
	}
	else if ( loadoutOffhand == "concussion_grenade" )
	{
		self setweaponammoclip( offhandSecondaryWeapon, 2 );
	}
	else
	{
		self setweaponammoclip( offhandSecondaryWeapon, 1 );
	}
	
	primaryWeapon = primaryName;
	self.primaryweapon = primaryWeapon;
	self.secondaryweapon = secondaryName;
	
	self botPlayerModelForWeapon( self.pers[ "primaryWeapon" ], getbaseweaponname( secondaryName ) );
	
	self.issniper = ( weaponclass( self.primaryweapon ) == "sniper" );
	
	self maps\mp\gametypes\_weapons::updatemovespeedscale( "primary" );
	
	// cac specialties that require loop threads
	self maps\mp\perks\_perks::cac_selector();
	
	self notify ( "changed_kit" );
	self notify( "bot_giveLoadout", allowCopycat );
}

/*
	Patches giveLoadout so that it doesn't use IsItemUnlocked
*/
botGetPerkUpgrade( perkName )
{
	perkUpgrade = tablelookup( "mp/perktable.csv", 1, perkName, 8 );
	
	if ( perkUpgrade == "" || perkUpgrade == "specialty_null" )
	{
		return "specialty_null";
	}
	
	if ( !isdefined( self.bot_pers.unlocks[ "upgraded_" + perkName ] ) || !self.bot_pers.unlocks[ "upgraded_" + perkName ] )
	{
		return "specialty_null";
	}
	
	return ( perkUpgrade );
}

/*
	Patches giveLoadout so that it doesn't use IsItemUnlocked
*/
botLoadoutAllPerks( loadoutEquipment, loadoutPerk1, loadoutPerk2, loadoutPerk3 )
{
	loadoutEquipment = maps\mp\perks\_perks::validateperk( 1, loadoutEquipment );
	loadoutPerk1 = maps\mp\perks\_perks::validateperk( 1, loadoutPerk1 );
	loadoutPerk2 = maps\mp\perks\_perks::validateperk( 2, loadoutPerk2 );
	loadoutPerk3 = maps\mp\perks\_perks::validateperk( 3, loadoutPerk3 );
	
	self maps\mp\perks\_perks::giveperk( loadoutEquipment );
	self maps\mp\perks\_perks::giveperk( loadoutPerk1 );
	self maps\mp\perks\_perks::giveperk( loadoutPerk2 );
	self maps\mp\perks\_perks::giveperk( loadoutPerk3 );
	
	perks[ 0 ] = loadoutPerk1;
	perks[ 1 ] = loadoutPerk2;
	perks[ 2 ] = loadoutPerk3;
	
	perkUpgrd[ 0 ] = tablelookup( "mp/perktable.csv", 1, loadoutPerk1, 8 );
	perkUpgrd[ 1 ] = tablelookup( "mp/perktable.csv", 1, loadoutPerk2, 8 );
	perkUpgrd[ 2 ] = tablelookup( "mp/perktable.csv", 1, loadoutPerk3, 8 );
	
	for ( i = 0; i < perkUpgrd.size; i++ )
	{
		upgrade = perkUpgrd[ i ];
		perk = perks[ i ];
		
		if ( upgrade == "" || upgrade == "specialty_null" )
		{
			continue;
		}
		
		if ( isdefined( self.bot_pers.unlocks[ "upgraded_" + perk ] ) && self.bot_pers.unlocks[ "upgraded_" + perk ] )
		{
			self maps\mp\perks\_perks::giveperk( upgrade );
		}
	}
	
}

/*
	Patches giveLoadout so that it doesn't use IsItemUnlocked
*/
botPlayerModelForWeapon( weapon, secondary )
{
	team = self.team;
	
	
	if ( isdefined( game[ team + "_model" ][ weapon ] ) )
	{
		[[ game[ team + "_model" ][ weapon ] ]]();
		return;
	}
	
	
	weaponclass = tablelookup( "mp/statstable.csv", 4, weapon, 2 );
	
	switch ( weaponclass )
	{
		case "weapon_smg":
			[[ game[ team + "_model" ][ "SMG" ] ]]();
			break;
			
		case "weapon_assault":
			weaponclass = tablelookup( "mp/statstable.csv", 4, secondary, 2 );
			
			if ( weaponclass == "weapon_shotgun" )
			{
				[[ game[ team + "_model" ][ "SHOTGUN" ] ]]();
			}
			else
			{
				[[ game[ team + "_model" ][ "ASSAULT" ] ]]();
			}
			
			break;
			
		case "weapon_sniper":
			if ( level.environment != "" && isdefined( self.bot_pers.unlocks[ "ghillie" ] ) && self.bot_pers.unlocks[ "ghillie" ] )
			{
				[[ game[ team + "_model" ][ "GHILLIE" ] ]]();
			}
			else
			{
				[[ game[ team + "_model" ][ "SNIPER" ] ]]();
			}
			
			break;
			
		case "weapon_lmg":
			[[ game[ team + "_model" ][ "LMG" ] ]]();
			break;
			
		case "weapon_riot":
			[[ game[ team + "_model" ][ "RIOT" ] ]]();
			break;
			
		default:
			[[ game[ team + "_model" ][ "ASSAULT" ] ]]();
			break;
	}
}

/*
	Make player ref attach to rocket ent
*/
tryUsePredatorMissileFix( lifeId )
{
	if ( isdefined( level.civilianjetflyby ) )
	{
		self iprintlnbold( &"MP_CIVILIAN_AIR_TRAFFIC" );
		return false;
	}
	
	self setusingremote( "remotemissile" );
	result = self maps\mp\killstreaks\_killstreaks::initridekillstreak();
	
	if ( result != "success" )
	{
		if ( result != "disconnect" )
		{
			self clearusingremote();
		}
		
		return false;
	}
	
	level thread _fireFix( lifeId, self );
	
	return true;
}

/*
	Make player ref attach to rocket ent
*/
_fireFix( lifeId, player )
{
	remoteMissileSpawnArray = getentarray( "remoteMissileSpawn", "targetname" );
	//assertEX( remoteMissileSpawnArray.size > 0 && getMapCustom( "map" ) != "", "No remote missile spawn points found.  Contact friendly neighborhood designer" );
	
	foreach ( spawn in remoteMissileSpawnArray )
	{
		if ( isdefined( spawn.target ) )
		{
			spawn.targetent = getent( spawn.target, "targetname" );
		}
	}
	
	if ( remoteMissileSpawnArray.size > 0 )
	{
		remoteMissileSpawn = player maps\mp\killstreaks\_remotemissile::getbestspawnpoint( remoteMissileSpawnArray );
	}
	else
	{
		remoteMissileSpawn = undefined;
	}
	
	if ( isdefined( remoteMissileSpawn ) )
	{
		startPos = remoteMissileSpawn.origin;
		targetPos = remoteMissileSpawn.targetent.origin;
		
		//thread drawLine( startPos, targetPos, 30, (0,1,0) );
		
		vector = vectornormalize( startPos - targetPos );
		startPos = vector_multiply( vector, 14000 ) + targetPos;
		
		//thread drawLine( startPos, targetPos, 15, (1,0,0) );
		
		rocket = magicbullet( "remotemissile_projectile_mp", startpos, targetPos, player );
	}
	else
	{
		upVector = ( 0, 0, level.missileremotelaunchvert );
		backDist = level.missileremotelaunchhorz;
		targetDist = level.missileremotelaunchtargetdist;
		
		forward = anglestoforward( player.angles );
		startpos = player.origin + upVector + forward * backDist * -1;
		targetPos = player.origin + forward * targetDist;
		
		rocket = magicbullet( "remotemissile_projectile_mp", startpos, targetPos, player );
	}
	
	if ( !isdefined( rocket ) )
	{
		player clearusingremote();
		return;
	}
	
	rocket thread maps\mp\gametypes\_weapons::addmissiletosighttraces( player.team );
	
	rocket thread maps\mp\killstreaks\_remotemissile::handledamage();
	
	rocket.lifeid = lifeId;
	rocket.type = "remote";
	MissileEyesFix( player, rocket );
}

/*
	Make player ref attach to rocket ent
*/
MissileEyesFix( player, rocket )
{
	//level endon ( "game_ended" );
	player endon( "joined_team" );
	player endon( "joined_spectators" );
	
	rocket thread maps\mp\killstreaks\_remotemissile::rocket_cleanupondeath();
	player thread maps\mp\killstreaks\_remotemissile::player_cleanupongameended( rocket );
	player thread maps\mp\killstreaks\_remotemissile::player_cleanuponteamchange( rocket );
	
	player visionsetmissilecamforplayer( "black_bw", 0 );
	
	player endon ( "disconnect" );
	
	if ( isdefined( rocket ) )
	{
		player visionsetmissilecamforplayer( game["thermal_vision"], 1.0 );
		player thread maps\mp\killstreaks\_remotemissile::delayedfofoverlay();
		player cameralinkto( rocket, "tag_origin" );
		player controlslinkto( rocket );
		
		// our additions
		player.rocket = rocket;
		rocket.owner = player;
		
		if ( getdvarint( "camera_thirdPerson" ) )
		{
			player setthirdpersondof( false );
		}
		
		rocket waittill( "death" );
		
		// is defined check required because remote missile doesnt handle lifetime explosion gracefully
		// instantly deletes its self after an explode and death notify
		if ( isdefined( rocket ) )
		{
			player maps\mp\_matchdata::logkillstreakevent( "predator_missile", rocket.origin );
		}
		
		player controlsunlink();
		player freezecontrolswrapper( true );
		player.rocket = undefined; // our addition
		
		// If a player gets the final kill with a hellfire, level.gameEnded will already be true at this point
		if ( !level.gameended || isdefined( player.finalkill ) )
		{
			player thread maps\mp\killstreaks\_remotemissile::staticeffect( 0.5 );
		}
		
		wait ( 0.5 );
		
		player thermalvisionfofoverlayoff();
		
		player cameraunlink();
		
		if ( getdvarint( "camera_thirdPerson" ) )
		{
			player setthirdpersondof( true );
		}
		
	}
	
	player clearusingremote();
}


/*
	Stable playstyle labels and bounded modifiers; never mutate skill presets.
*/
personalityName()
{
	if ( !isdefined( self.bot_pers.personality ) )
	{
		return "balanced";
	}
	switch ( self.bot_pers.personality )
	{
		case 0: return "balanced";
		case 1: return "aggressive";
		case 2: return "defensive";
		case 3: return "tactical";
		case 4: return "objective";
		case 5: return "support";
		case 6: return "opportunist";
	}
	return "balanced";
}

personalityChance( action, base )
{
	if ( !getdvarint( "bots_personality" ) || !isdefined( self.bot_pers.personality ) )
	{
		return self adaptiveBehaviorChance( action, base );
	}
	if ( base <= 0 || base >= 100 )
	{
		return base;
	}
	factor = 100;
	switch ( self.bot_pers.personality )
	{
		case 1:
			if ( action == "sprint" )
			{
				factor = 125;
			}
			else if ( action == "camp" )
			{
				factor = 50;
			}
			else if ( action == "follow" )
			{
				factor = 75;
			}
			else if ( action == "jump" )
			{
				factor = 115;
			}
			break;
		case 2:
			if ( action == "sprint" )
			{
				factor = 70;
			}
			else if ( action == "camp" )
			{
				factor = 150;
			}
			else if ( action == "crouch" )
			{
				factor = 140;
			}
			else if ( action == "jump" )
			{
				factor = 70;
			}
			break;
		case 3:
			if ( action == "sprint" )
			{
				factor = 90;
			}
			else if ( action == "nade" )
			{
				factor = 125;
			}
			else if ( action == "strafe" )
			{
				factor = 115;
			}
			else if ( action == "jump" )
			{
				factor = 80;
			}
			break;
		case 4:
			if ( action == "camp" )
			{
				factor = 50;
			}
			else if ( action == "follow" )
			{
				factor = 110;
			}
			else if ( action == "sprint" )
			{
				factor = 110;
			}
			break;
		case 5:
			if ( action == "follow" )
			{
				factor = 160;
			}
			else if ( action == "sprint" )
			{
				factor = 85;
			}
			else if ( action == "camp" )
			{
				factor = 80;
			}
			break;
		case 6:
			if ( action == "nade" )
			{
				factor = 115;
			}
			else if ( action == "sprint" )
			{
				factor = 110;
			}
			else if ( action == "strafe" )
			{
				factor = 110;
			}
			else if ( action == "camp" )
			{
				factor = 80;
			}
			break;
	}
	chance = self adaptiveBehaviorChance( action, int( clamp( base * factor / 100.0, 0, 100 ) ) );
	if ( getdvarint( "bots_streak_preserve" ) && self phase12Skill() >= 4 && self phase12Streak() >= 6 )
	{
		if ( action == "sprint" )
			chance = int( chance * 0.8 );
		if ( action == "camp" )
			chance = int( min( 100, chance + min( 15, ( self phase12Streak() ) ) ) );
	}
	return chance;
}

/*
	Optional tactical preferences, independent of aim and skill.
	All values are percentages of the original timing or threshold.
*/
personalityTacticalScale( action, base )
{
	if ( !getdvarint( "bots_personality" ) || !getdvarint( "bots_personality_tactics" ) || !isdefined( self.bot_pers.personality ) )
	{
		return base;
	}
	factor = 100;
	switch ( self.bot_pers.personality )
	{
		case 1:
			if ( action == "retreat_health" ) factor = 80;
			else if ( action == "flank_delay" ) factor = 85;
			else if ( action == "camp_time" ) factor = 60;
			break;
		case 2:
			if ( action == "retreat_health" ) factor = 140;
			else if ( action == "cover_delay" ) factor = 75;
			else if ( action == "flank_delay" ) factor = 140;
			else if ( action == "camp_time" ) factor = 120;
			break;
		case 3:
			if ( action == "flank_delay" ) factor = 65;
			else if ( action == "cover_delay" ) factor = 85;
			else if ( action == "camp_time" ) factor = 75;
			break;
		case 4:
			if ( action == "camp_time" ) factor = 50;
			break;
		case 5:
			if ( action == "retreat_health" ) factor = 120;
			else if ( action == "camp_time" ) factor = 80;
			break;
		case 6:
			if ( action == "flank_delay" ) factor = 80;
			else if ( action == "camp_time" ) factor = 70;
			break;
	}
	return int( base * factor / 100 );
}

/*
	Load optional weapon-class crouch preferences.
*/
loadLearnedCombat( mapname )
{
	level.learnedCombat = [];
	if ( !getdvarint( "bots_learned_combat" ) )
		return;
	filename = "learned/" + mapname + "_" + getdvar( "g_gametype" ) + "_combat.csv";
	if ( !BotBuiltinFileExists( filename ) )
		return;
	res = getWaypointLinesFromFile( filename );
	if ( !res.lines.size || res.lines.size > 65 )
		return;
	header = strtok( res.lines[ 0 ], "," );
	if ( header.size != 2 || header[ 0 ] != "BWCOMBAT1" || int( header[ 1 ] ) != res.lines.size - 1 )
		return;
	profiles = [];
	for ( i = 1; i < res.lines.size; i++ )
	{
		if ( res.lines[ i ] == "" )
			continue;
		parts = strtok( res.lines[ i ], "," );
		if ( parts.size != 2 )
			return;
		value = int( parts[ 1 ] );
		if ( value < 0 || value > 100 || "" + value != parts[ 1 ] || isdefined( profiles[ parts[ 0 ] ] ) )
			return;
		profiles[ parts[ 0 ] ] = value;
	}
	level.learnedCombat = profiles;
}


/*
	Temporary encounter bias; never changes aim or skill.
*/
adaptiveBehaviorChance( action, base )
{
	if ( base <= 0 || base >= 100 || !getdvarint( "bots_adaptive_behavior" ) || !isdefined( self.bot.adaptive_last_death ) || !isdefined( self.bot.adaptive_last_kill ) )
		return base;
	now = gettime();
	factor = 100;
	if ( now - self.bot.adaptive_last_death < 30000 && self.bot.adaptive_streak >= 2 && self.bot.adaptive_last_death >= self.bot.adaptive_last_kill )
	{
		if ( action == "sprint" ) factor = 85;
		else if ( action == "crouch" ) factor = 115;
		else if ( action == "camp" ) factor = 85;
	}
	else if ( now - self.bot.adaptive_last_kill < 15000 && self.bot.adaptive_last_kill > self.bot.adaptive_last_death )
	{
		if ( action == "sprint" ) factor = 110;
		else if ( action == "camp" ) factor = 90;
	}
	return int( clamp( base * factor / 100.0, 0, 100 ) );
}

/* Optional console-only stability diagnostics. */
BotDiag( category, fields )
{
	if ( !getdvarint( "bots_main_diag" ) )
		return;
	if ( !isdefined( level.bots_diag_seq ) )
		level.bots_diag_seq = 0;
	level.bots_diag_seq++;
	BotBuiltinPrintConsole( "BWDIAG|" + level.bots_diag_seq + "|" + gettime() + "|" + category + "|" + fields );
}

BotDiagWatchdog()
{
	while ( !isdefined( level.players ) )
		wait 0.05;
	last = gettime();
	lastHeartbeat = last;
	ticks = 0;
	for ( ;; )
	{
		wait 5;
		now = gettime();
		drift = now - last - 5000;
		last = now;
		if ( !getdvarint( "bots_main_diag" ) )
			continue;
		ticks++;
		heartbeat = getdvarint( "bots_diag_heartbeat_seconds" );
		if ( heartbeat < 5 || heartbeat > 60 )
			heartbeat = 5;
		if ( now - lastHeartbeat >= heartbeat * 1000 )
		{
			BotDiag( "HB", "tick=" + ticks + ";driftms=" + drift + ";players=" + level.players.size );
			lastHeartbeat = now;
		}
		if ( drift >= 250 )
			BotDiag( "STALL", "driftms=" + drift );
		if ( ticks % 12 == 0 )
			BotDiagCensus();
	}
}

BotDiagCensus()
{
	bots = 0;
	for ( i = 0; i < level.players.size; i++ )
	{
		if ( isdefined( level.players[ i ] ) && level.players[ i ] is_bot() )
			bots++;
	}
	tracked = 0;
	if ( isdefined( level.bots ) )
		tracked = level.bots.size;
	waypoints = 0;
	if ( isdefined( level.waypoints ) )
		waypoints = level.waypoints.size;
	BotDiag( "CENSUS", "when=periodic;map=" + getdvar( "mapname" ) + ";players=" + level.players.size + ";humans=" + ( level.players.size - bots ) + ";bots=" + bots + ";tracked=" + tracked + ";waypoints=" + waypoints );
}

/* Optional offline policy, loaded once per map. */
loadLearnedPolicy( mapname )
{
	level.learnedPolicy = [];
	level.bw_policy_id = getdvar( "bots_policy_id" );
	level.bw_policy_status = [];
	if ( !getdvarint( "bots_learned_policy" ) )
		return;
	mode = getdvar( "g_gametype" );
	names = [];
	names[ 0 ] = "all_all";
	names[ 1 ] = "all_" + mode;
	names[ 2 ] = mapname + "_" + mode;
	for ( n = 0; n < names.size; n++ )
	{
		filename = "learned/" + names[ n ] + "_policy.csv";
		level.bw_policy_status[ n ] = "missing";
		if ( !BotBuiltinFileExists( filename ) )
			continue;
		level.bw_policy_status[ n ] = "invalid";
		res = getWaypointLinesFromFile( filename );
		count = res.lines.size;
		if ( count && res.lines[ count - 1 ] == "" )
			count--;
		if ( count < 2 || count > 65 )
			continue;
		header = strtok( res.lines[ 0 ], "," );
		if ( header.size != 2 || header[ 0 ] != "BWPOLICY1" || int( header[ 1 ] ) != count - 1 )
			continue;
		profiles = [];
		valid = true;
		for ( i = 1; i < count; i++ )
		{
			parts = strtok( res.lines[ i ], "," );
			if ( parts.size != 6 || isdefined( profiles[ parts[ 0 ] ] ) )
			{
				valid = false;
				break;
			}
			values = [];
			for ( j = 1; j < 6; j++ )
			{
				v = int( parts[ j ] );
				if ( v < 0 || v > 100 || "" + v != parts[ j ] )
				{
					valid = false;
					break;
				}
				values[ j - 1 ] = v;
			}
			if ( !valid )
				break;
			profiles[ parts[ 0 ] ] = values;
		}
		if ( valid )
		{
			level.learnedPolicy[ n ] = profiles;
			level.bw_policy_status[ n ] = "" + ( count - 1 );
		}
	}
	if ( getdvarint( "bots_policy_diag" ) )
		BotBuiltinPrintConsole( "BWPOLICY|load|id=" + level.bw_policy_id + "|map=" + mapname + "|mode=" + mode + "|influence=" + getdvarint( "bots_learned_policy_influence" ) + "|global=" + level.bw_policy_status[ 0 ] + "|mode_rows=" + level.bw_policy_status[ 1 ] + "|map_rows=" + level.bw_policy_status[ 2 ] );
}

/* Fixed-category diagnostic counts, flushed once per minute. */
BotDiagCount( kind )
{
	if ( !isdefined( level.bw_diag_counts ) )
		level.bw_diag_counts = [];
	if ( !isdefined( level.bw_diag_counts[ kind ] ) )
		level.bw_diag_counts[ kind ] = 0;
	level.bw_diag_counts[ kind ]++;
}

BotDiagSummaryReport()
{
	if ( !isdefined( level.bw_diag_counts ) )
		return;
	if ( getdvarint( "bots_diag_summary" ) )
	{
		keys = getarraykeys( level.bw_diag_counts );
		if ( keys.size )
		{
			line = "BWSUMMARY|map=" + getdvar( "mapname" );
			for ( i = 0; i < keys.size; i++ )
				line += "|" + keys[ i ] + "=" + level.bw_diag_counts[ keys[ i ] ];
			BotBuiltinPrintConsole( line );
		}
	}
	level.bw_diag_counts = [];
}

/* Counts eligible profile resolutions, not executed actions. Scope 4 = miss. */
BotPolicyCount( index, scope, changed )
{
	if ( !isdefined( level.bw_policy_counts ) )
		level.bw_policy_counts = [];
	if ( !isdefined( level.bw_policy_counts[ index ] ) )
	{
		counter = spawnstruct();
		counter.scopes = [];
		for ( i = 0; i < 5; i++ )
			counter.scopes[ i ] = 0;
		counter.changed = 0;
		level.bw_policy_counts[ index ] = counter;
	}
	counter = level.bw_policy_counts[ index ];
	counter.scopes[ scope ]++;
	if ( changed )
		counter.changed++;
}

BotPolicyReport()
{
	if ( getdvarint( "bots_policy_diag" ) && getdvarint( "bots_learned_policy" ) && isdefined( level.bw_policy_status ) )
	{
		names = [];
		names[ 0 ] = "crouch";
		names[ 1 ] = "sprint";
		names[ 2 ] = "ads";
		names[ 3 ] = "turn";
		line = "BWPOLICY|minute|id=" + level.bw_policy_id + "|map=" + getdvar( "mapname" ) + "|mode=" + getdvar( "g_gametype" ) + "|influence=" + getdvarint( "bots_learned_policy_influence" );
		for ( i = 0; i < 4; i++ )
		{
			hits = 0;
			misses = 0;
			changed = 0;
			if ( isdefined( level.bw_policy_counts ) && isdefined( level.bw_policy_counts[ i ] ) )
			{
				counter = level.bw_policy_counts[ i ];
				for ( j = 0; j < 4; j++ )
					hits += counter.scopes[ j ];
				misses = counter.scopes[ 4 ];
				changed = counter.changed;
			}
			line += "|" + names[ i ] + "=" + hits + "," + misses + "," + changed;
		}
		for ( j = 0; j < 4; j++ )
		{
			total = 0;
			for ( i = 0; i < 4; i++ )
			{
				if ( isdefined( level.bw_policy_counts ) && isdefined( level.bw_policy_counts[ i ] ) )
					total += level.bw_policy_counts[ i ].scopes[ j ];
			}
			line += "|scope" + j + "=" + total;
		}
		BotBuiltinPrintConsole( line );
	}
	level.bw_policy_counts = [];
}


/* Phase 12: optional map-local name assignments, exact case-insensitive names. */
loadNamedPersonalities()
{
	level.bw_named_personalities = [];
	if ( !getdvarint( "bots_personality_named" ) || !BotBuiltinFileExists( "bot_personalities.csv" ) )
		return;
	res = getWaypointLinesFromFile( "bot_personalities.csv" );
	if ( res.lines.size > 257 )
		return;
	for ( i = 0; i < res.lines.size; i++ )
	{
		if ( res.lines[ i ] == "" )
			continue;
		parts = strtok( res.lines[ i ], "," );
		if ( parts.size != 2 )
			continue;
		profile = namedPersonalityIndex( tolower( parts[ 1 ] ) );
		if ( profile < 0 || parts[ 0 ] == "" || parts[ 0 ].size > 64 )
			continue;
		key = tolower( parts[ 0 ] );
		if ( !isdefined( level.bw_named_personalities[ key ] ) )
			level.bw_named_personalities[ key ] = profile;
	}
}

namedPersonalityIndex( name )
{
	switch ( name )
	{
		case "balanced": return 0;
		case "aggressive":
		case "rush":
		case "rusher": return 1;
		case "defensive":
		case "defender": return 2;
		case "tactical":
		case "flanker": return 3;
		case "objective": return 4;
		case "support": return 5;
		case "opportunist": return 6;
	}
	return -1;
}

phase12Skill()
{
	return int( max( 1, min( 7, self.bot_pers.skill.base ) ) );
}

phase12Fair()
{
	return getdvarint( "bots_human_perception" ) && getdvarint( "bots_human_fairness" );
}

phase12Awareness()
{
	return getdvarint( "bots_human_perception" ) && getdvarint( "bots_skill_awareness" );
}

phase12Streak()
{
	if ( !isdefined( self.bw_life_streak ) )
		return 0;
	return self.bw_life_streak;
}

/* Only use observed game state; unknown ownership is not treated as hostile. */
phase12EnemyOwner( owner )
{
	if ( !isdefined( owner ) || !isplayer( owner ) || owner == self )
		return false;
	if ( !level.teambased )
		return true;
	return isdefined( owner.team ) && isdefined( self.team ) && owner.team != self.team;
}

/* 0 none, 1 Harrier, 2 helicopter, 3 AC-130. No enemy coordinates returned. */
phase12AirThreat()
{
	if ( isdefined( level.ac130player ) && self phase12EnemyOwner( level.ac130player ) )
		return 3;
	if ( isdefined( level.chopper ) )
	{
		if ( isdefined( level.chopper.gunner ) && self phase12EnemyOwner( level.chopper.gunner ) )
			return 2;
		if ( isdefined( level.chopper.owner ) && self phase12EnemyOwner( level.chopper.owner ) )
			return 2;
	}
	if ( isdefined( level.harriers ) )
	{
		for ( i = 0; i < level.harriers.size && i < 16; i++ )
		{
			plane = level.harriers[ i ];
			if ( !isdefined( plane ) )
				continue;
			if ( isdefined( plane.owner ) )
			{
				if ( self phase12EnemyOwner( plane.owner ) )
					return 1;
				continue;
			}
			if ( level.teambased && isdefined( plane.team ) && isdefined( self.team ) && plane.team != self.team )
				return 1;
		}
	}
	return 0;
}

/* Approximate roof test, not a guarantee against splash damage. */
phase12Roof( pos )
{
	start = pos + ( 0, 0, 55 );
	return !bullettracepassed( start, start + ( 0, 0, 768 ), false, self );
}

/* Independent context stream: does not alter BWTELEMETRY schema or existing training. */
phase12ContextSample()
{
	roof = 0;
	if ( self phase12Roof( self.origin ) )
		roof = 1;
	cold = 0;
	if ( self _hasperk( "specialty_coldblooded" ) )
		cold = 1;
	speed = int( distance( ( 0, 0, 0 ), self getvelocity() ) );
	life = 0;
	if ( isdefined( self.bw_telemetry_life ) )
		life = self.bw_telemetry_life;
	BotBuiltinPrintConsole( "BWCONTEXT|1|" + getdvar( "mapname" ) + "|" + getdvar( "g_gametype" ) + "|" + gettime() + "|" + self.bw_telemetry_id + "|" + life + "|" + ( self phase12Streak() ) + "|" + ( self phase12AirThreat() ) + "|" + cold + "|" + roof + "|" + speed + "|" + ( self getstance() ) + "|" + int( self playerads() * 100 ) );
}

/* One selected bot, sampled by the existing one-second bot telemetry loop.
   This records decision state, not hidden opponents' positions. */
phase13TraceSample()
{
	if ( !isdefined( self.bot ) || !isdefined( self.bot_pers ) )
		return;
	now = gettime();
	dotValue = -1001;
	radius = -1;
	if ( isdefined( self.bot.phase13_scan_time ) && now - self.bot.phase13_scan_time <= 1000 )
	{
		dotValue = self.bot.phase13_dot;
		radius = self.bot.phase13_range;
	}
	state = 0;
	visibleMs = -1;
	streak = -1;
	if ( isdefined( self.bot.target ) && isdefined( self.bot.target.entity ) )
	{
		state = 2;
		if ( self.bot.target.trace_time && !self.bot.target.no_trace_time )
		{
			state = 1;
			if ( isplayer( self.bot.target.entity ) )
				streak = self.bot.target.entity phase12Streak();
		}
		if ( isdefined( self.bot.target.human_visible_ms ) )
			visibleMs = self.bot.target.human_visible_ms;
	}
	goal = ( 0, 0, 0 );
	hasGoal = 0;
	if ( isdefined( self.bot.towards_goal ) )
	{
		goal = self.bot.towards_goal;
		hasGoal = 1;
	}
	holding = 0;
	if ( isdefined( self.bot.phase12_air_hold ) && now < self.bot.phase12_air_hold )
		holding = 1;
	roof = 0;
	if ( self phase12Roof( self.origin ) )
		roof = 1;
	profile = -1;
	if ( isdefined( self.bot_pers.personality ) )
		profile = self.bot_pers.personality;
	life = 0;
	if ( isdefined( self.bw_telemetry_life ) )
		life = self.bw_telemetry_life;
	angles = self getplayerangles();
	pos = self.origin;
	attack = 0;
	if ( self attackbuttonpressed() )
		attack = 1;
	record = "BWTRACE|1|" + getdvar( "mapname" ) + "|" + getdvar( "g_gametype" ) + "|" + now + "|" + self.bw_telemetry_id + "|" + life + "|" + int( pos[ 0 ] ) + "|" + int( pos[ 1 ] ) + "|" + int( pos[ 2 ] ) + "|" + int( angles[ 1 ] * 100 ) + "|" + profile + "|" + ( self phase12Skill() ) + "|" + dotValue + "|" + radius + "|" + state + "|" + visibleMs + "|" + attack;
	cold = 0;
	if ( self _hasperk( "specialty_coldblooded" ) )
		cold = 1;
	record += "|" + ( self phase12AirThreat() ) + "|" + roof + "|" + holding + "|" + ( self phase12Streak() ) + "|" + streak + "|" + hasGoal + "|" + int( goal[ 0 ] ) + "|" + int( goal[ 1 ] ) + "|" + int( goal[ 2 ] ) + "|" + cold;
	BotBuiltinPrintConsole( record );
}
