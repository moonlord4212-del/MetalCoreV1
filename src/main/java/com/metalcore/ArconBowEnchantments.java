package com.metalcore;

import java.util.UUID;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.world.InteractionResultHolder;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.attributes.Attribute;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.AbstractArrow;
import net.minecraft.world.item.BowItem;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.enchantment.Enchantment;
import net.minecraft.world.item.enchantment.EnchantmentHelper;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.minecraft.server.level.ServerLevel;
import net.minecraftforge.event.entity.ProjectileImpactEvent;
import net.minecraftforge.event.entity.living.LivingExperienceDropEvent;
import net.minecraftforge.event.entity.living.LivingKnockBackEvent;
import net.minecraftforge.event.entity.player.ArrowLooseEvent;
import net.minecraftforge.event.entity.player.ArrowNockEvent;
import net.minecraftforge.registries.RegistryObject;

public final class ArconBowEnchantments {
    private static final String PREFIX="arcon_enchantment_";
    private static final String BOW="arcon_bow_projectile";
    private static final UUID DRAW=UUID.fromString("b7a5e1b4-9f4b-4b72-a5e3-1e7a0a4b2001");
    private static final UUID SLOW=UUID.fromString("b7a5e1b4-9f4b-4b72-a5e3-1e7a0a4b2002");
    private static final UUID ACID=UUID.fromString("b7a5e1b4-9f4b-4b72-a5e3-1e7a0a4b2003");
    private ArconBowEnchantments() {}

    public static int level(ItemStack stack,String id) {
        RegistryObject<Enchantment> holder=ModEnchantments.get(id);
        return stack.isEmpty()||holder==null?0:EnchantmentHelper.getItemEnchantmentLevel(holder.get(),stack);
    }
    private static double itemValue(ItemStack stack,String id) {
        int l=level(stack,id); RegistryObject<Enchantment> h=ModEnchantments.get(id);
        return l<=0||h==null||!(h.get() instanceof ArconEnchantment a)?0.0D:a.spec().value(l);
    }
    private static int arrowLevel(AbstractArrow arrow,String id) {
        return arrow.getPersistentData().getInt(PREFIX+id);
    }
    private static double arrowValue(AbstractArrow arrow,String id) {
        int l=arrowLevel(arrow,id); RegistryObject<Enchantment> h=ModEnchantments.get(id);
        return l<=0||h==null||!(h.get() instanceof ArconEnchantment a)?0.0D:a.spec().value(l);
    }

    public static void onBowNock(ArrowNockEvent event) {
        if(!event.hasAmmo()&&level(event.getBow(),"infinity_arcon")>0)
            event.setAction(InteractionResultHolder.consume(event.getBow()));
    }
    public static void onBowLoose(ArrowLooseEvent event) {
        int l=level(event.getBow(),"quick_draw");
        if(l>0&&event.getCharge()>0) {
            double reduction=itemValue(event.getBow(),"quick_draw")/100.0D;
            event.setCharge((int)Math.ceil(event.getCharge()/(1.0D-reduction)));
        }
        double rapid=itemValue(event.getBow(),"rapid_fire")/100.0D;
        double reaction=itemValue(event.getBow(),"reaction")/100.0D;
        if(!event.getLevel().isClientSide&&(rapid>0.0D||reaction>0.0D)) {
            double reduction=1.0D-(1.0D-rapid)*(1.0D-reaction);
            var playerData=event.getEntity().getPersistentData();
            double accumulated=playerData.getDouble("arcon_bow_cooldown_fraction")+reduction*10.0D;
            int savedTicks=(int)Math.floor(accumulated);
            playerData.putDouble("arcon_bow_cooldown_fraction",accumulated-savedTicks);
            event.getEntity().getCooldowns().addCooldown(event.getBow().getItem(),Math.max(1,10-savedTicks));
        }
    }
    public static boolean shouldSaveDurability(ItemStack bow,LivingEntity user) {
        double chance=itemValue(bow,"preservation")/100.0D;
        return !user.level().isClientSide&&bow.getItem() instanceof BowItem
                &&chance>0.0D&&user.getRandom().nextDouble()<chance;
    }

    public static void onArrowSpawn(AbstractArrow arrow,Player shooter) {
        CompoundTag t=arrow.getPersistentData();
        t.putBoolean(BOW,true);
        t.putDouble("arcon_bow_start_x",arrow.getX()); t.putDouble("arcon_bow_start_y",arrow.getY());
        t.putDouble("arcon_bow_start_z",arrow.getZ()); t.putDouble("arcon_bow_last_x",arrow.getX());
        t.putDouble("arcon_bow_last_y",arrow.getY()); t.putDouble("arcon_bow_last_z",arrow.getZ());
        t.putDouble("arcon_bow_travel_distance",0.0D);
        double fire=arrowValue(arrow,"flame_shot");
        if(fire>0.0D) arrow.setSecondsOnFire((int)Math.ceil(fire));
        int k=arrowLevel(arrow,"knockback_arcon");
        if(k>0) {
            double force=k==1?1.0D:k==2?2.0D:2.0D*Math.pow(1.1D,k-2);
            arrow.setKnockback(Math.min(2,k));
            t.putDouble("arcon_bow_knockback_multiplier",k==1?1.0D:force/2.0D);
        }
        double steady=arrowValue(arrow,"steady_hand")/100.0D;
        if(steady>0.0D) {
            Vec3 v=arrow.getDeltaMovement(); double speed=v.length();
            Vec3 drift=new Vec3(shooter.getDeltaMovement().x,0.0D,shooter.getDeltaMovement().z).scale(steady);
            Vec3 corrected=v.subtract(drift);
            if(speed>1.0E-6D&&corrected.lengthSqr()>1.0E-8D)
                arrow.setDeltaMovement(corrected.normalize().scale(speed));
        }
    }

    public static void tickArrow(AbstractArrow arrow,boolean inGround) {
        if(arrow.level().isClientSide||!arrow.getPersistentData().getBoolean(BOW)) return;
        CompoundTag t=arrow.getPersistentData(); Vec3 now=arrow.position();
        Vec3 last=new Vec3(t.getDouble("arcon_bow_last_x"),t.getDouble("arcon_bow_last_y"),t.getDouble("arcon_bow_last_z"));
        if(t.contains("arcon_bow_last_x"))
            t.putDouble("arcon_bow_travel_distance",t.getDouble("arcon_bow_travel_distance")+now.distanceTo(last));
        t.putDouble("arcon_bow_last_x",now.x); t.putDouble("arcon_bow_last_y",now.y); t.putDouble("arcon_bow_last_z",now.z);
        if(inGround) return;
        double stab=arrowValue(arrow,"stabilization")/100.0D;
        double weight=arrowValue(arrow,"weightlessness")/100.0D;
        double gravity=1.0D-(1.0D-stab)*(1.0D-weight);
        if(gravity>=0.999D) arrow.setNoGravity(true);
        else {
            if(arrow.isNoGravity()) arrow.setNoGravity(false);
            if(gravity>0.0D) arrow.setDeltaMovement(arrow.getDeltaMovement().add(0.0D,0.05D*gravity*0.99D,0.0D));
        }
        double range=arrowValue(arrow,"long_range")/100.0D;
        if(range>0.0D&&!arrow.isInWater()) {
            double drag=0.99D+0.01D*range;
            arrow.setDeltaMovement(arrow.getDeltaMovement().scale(drag/0.99D));
        }
    }

    public static void onProjectileImpact(ProjectileImpactEvent event) {
        if(!(event.getProjectile() instanceof AbstractArrow arrow)||arrow.level().isClientSide
                ||!arrow.getPersistentData().getBoolean(BOW)||!(arrow.level() instanceof ServerLevel server)) return;
        double radius=arrowValue(arrow,"black_microhole");
        if(radius<=0.0D) return;
        Vec3 anchor=event.getRayTraceResult().getLocation();
        if(event.getRayTraceResult() instanceof net.minecraft.world.phys.EntityHitResult hit
                &&hit.getEntity() instanceof LivingEntity living) anchor=living.position();
        AABB bounds=new AABB(anchor.x,anchor.y,anchor.z,anchor.x,anchor.y,anchor.z).inflate(radius);
        long expires=server.getGameTime()+100L;
        for(Mob mob:server.getEntitiesOfClass(Mob.class,bounds)) {
            if(mob.position().distanceToSqr(anchor)>radius*radius) continue;
            CompoundTag t=mob.getPersistentData();
            t.putLong("arcon_bow_microhole_until",expires);
            t.putDouble("arcon_bow_microhole_x",anchor.x); t.putDouble("arcon_bow_microhole_y",anchor.y);
            t.putDouble("arcon_bow_microhole_z",anchor.z); t.putDouble("arcon_bow_microhole_strength",0.08D);
        }
    }

    public static boolean isBeyondStartDistance(AbstractArrow arrow,LivingEntity target,double distance) {
        CompoundTag t=arrow.getPersistentData();
        Vec3 start=new Vec3(t.getDouble("arcon_bow_start_x"),t.getDouble("arcon_bow_start_y"),t.getDouble("arcon_bow_start_z"));
        return start.distanceTo(target.position())>distance;
    }
    public static float applyArmorPenetration(AbstractArrow arrow,LivingEntity target,float damage,double percent) {
        if(!arrow.getPersistentData().getBoolean(BOW)||percent<=0.0D) return damage;
        double armor=target.getArmorValue(), toughness=target.getAttributeValue(Attributes.ARMOR_TOUGHNESS);
        double divisor=2.0D+toughness/4.0D, input=Math.max(0.0D,damage);
        double oldArmor=Math.min(20.0D,Math.max(armor*0.2D,armor-input/divisor));
        double remaining=armor*(1.0D-Math.min(100.0D,percent)/100.0D);
        double newArmor=Math.min(20.0D,Math.max(remaining*0.2D,remaining-input/divisor));
        double oldMultiplier=Math.max(0.01D,1.0D-oldArmor/25.0D);
        double newMultiplier=Math.max(0.0D,1.0D-newArmor/25.0D);
        return (float)(damage*newMultiplier/oldMultiplier);
    }
    public static float modifyArrowDamage(AbstractArrow arrow,LivingEntity target,float amount) {
        if(!arrow.getPersistentData().getBoolean(BOW)) return amount;
        double perTen=arrowValue(arrow,"distance_damage");
        double travelled=arrow.getPersistentData().getDouble("arcon_bow_travel_distance");
        if(perTen>0.0D&&travelled>0.0D) amount*=(float)(1.0D+(travelled/10.0D)*perTen/100.0D);
        double lucky=arrowValue(arrow,"lucky_shot");
        if(lucky>0.0D&&target.getRandom().nextDouble()<lucky/100.0D) amount*=1.25F;
        return amount;
    }

    public static void applyAcid(LivingEntity target,double percent) {
        CompoundTag t=target.getPersistentData();
        t.putLong("arcon_bow_acid_until",target.level().getGameTime()+100L);
        t.putDouble("arcon_bow_acid_percent",Math.max(t.getDouble("arcon_bow_acid_percent"),percent));
    }
    public static void applySlow(LivingEntity target,double percent) {
        CompoundTag t=target.getPersistentData();
        t.putLong("arcon_bow_slow_until",target.level().getGameTime()+40L);
        t.putDouble("arcon_bow_slow_percent",Math.max(t.getDouble("arcon_bow_slow_percent"),percent));
    }
    public static void applyStun(LivingEntity target,double chance) {
        if(!(target instanceof Mob mob)||mob.isNoAi()||mob.getRandom().nextDouble()>=chance/100.0D) return;
        mob.setNoAi(true); CompoundTag t=mob.getPersistentData();
        t.putBoolean("arcon_bow_stun_restore_ai",true);
        t.putLong("arcon_bow_stun_until",mob.level().getGameTime()+10L);
    }
    public static void interruptDash(LivingEntity target,double chance) {
        if (!(target instanceof Mob mob)) return;
        Vec3 motion = mob.getDeltaMovement();
        boolean dashing = mob.isSprinting() || motion.x * motion.x + motion.z * motion.z > 0.04D;
        if (!dashing || mob.getRandom().nextDouble() >= chance / 100.0D) return;
        mob.setSprinting(false);
        mob.getNavigation().stop();
        mob.setTarget(null);
        mob.setDeltaMovement(0.0D, motion.y, 0.0D);
    }

    public static void tickLiving(LivingEntity entity) {
        if(entity.level().isClientSide) return;
        long now=entity.level().getGameTime(); CompoundTag t=entity.getPersistentData();
        if(entity instanceof Mob mob&&t.getBoolean("arcon_bow_stun_restore_ai")&&now>=t.getLong("arcon_bow_stun_until")) {
            mob.setNoAi(false); t.remove("arcon_bow_stun_restore_ai"); t.remove("arcon_bow_stun_until");
        }
        refresh(entity,Attributes.ARMOR,ACID,"arcon_bow_acid_until","arcon_bow_acid_percent",now);
        refresh(entity,Attributes.MOVEMENT_SPEED,SLOW,"arcon_bow_slow_until","arcon_bow_slow_percent",now);
        if(entity instanceof Player player) {
            AttributeInstance movement=player.getAttribute(Attributes.MOVEMENT_SPEED);
            if(movement!=null) {
                movement.removeModifier(DRAW);
                if(player.isUsingItem()&&player.getUseItem().getItem() instanceof BowItem) {
                    double pct=itemValue(player.getUseItem(),"light_hand")/100.0D;
                    if(pct>0.0D) movement.addTransientModifier(new AttributeModifier(DRAW,
                            "Arcon light hand",4.0D*pct,AttributeModifier.Operation.MULTIPLY_TOTAL));
                }
            }
        }
        long until=t.getLong("arcon_bow_microhole_until");
        if(until>now) {
            Vec3 anchor=new Vec3(t.getDouble("arcon_bow_microhole_x"),t.getDouble("arcon_bow_microhole_y"),t.getDouble("arcon_bow_microhole_z"));
            Vec3 toward=anchor.subtract(entity.position());
            if(toward.lengthSqr()>0.04D)
                entity.setDeltaMovement(entity.getDeltaMovement().add(toward.normalize().scale(t.getDouble("arcon_bow_microhole_strength"))));
        } else if(until!=0L) {
            t.remove("arcon_bow_microhole_until"); t.remove("arcon_bow_microhole_x");
            t.remove("arcon_bow_microhole_y"); t.remove("arcon_bow_microhole_z"); t.remove("arcon_bow_microhole_strength");
        }
    }
    private static void refresh(LivingEntity entity,Attribute attribute,UUID id,String untilKey,String pctKey,long now) {
        AttributeInstance instance=entity.getAttribute(attribute); if(instance==null) return;
        instance.removeModifier(id); CompoundTag t=entity.getPersistentData(); long until=t.getLong(untilKey);
        if(until>now) {
            double amount=-Math.max(0.0D,Math.min(100.0D,t.getDouble(pctKey)))/100.0D;
            instance.addTransientModifier(new AttributeModifier(id,"Arcon bow temporary effect",amount,AttributeModifier.Operation.MULTIPLY_TOTAL));
        } else if(until!=0L) { t.remove(untilKey); t.remove(pctKey); }
    }

    public static void onExperienceDrop(LivingExperienceDropEvent event) {
        DamageSource source=event.getEntity().getLastDamageSource();
        if(source==null||!(source.getDirectEntity() instanceof AbstractArrow arrow)
                ||!arrow.getPersistentData().getBoolean(BOW)) return;
        double bonus=arrowValue(arrow,"experienced");
        if(bonus>0.0D) event.setDroppedExperience((int)Math.ceil(event.getDroppedExperience()*(1.0D+bonus/100.0D)));
    }
    public static void onKnockback(LivingKnockBackEvent event) {
        DamageSource source=event.getEntity().getLastDamageSource();
        if(source==null||!(source.getDirectEntity() instanceof AbstractArrow arrow)
                ||!arrow.getPersistentData().getBoolean(BOW)) return;
        double multiplier=arrow.getPersistentData().getDouble("arcon_bow_knockback_multiplier");
        if(multiplier>0.0D) event.setStrength((float)(event.getStrength()*multiplier));
    }
}
