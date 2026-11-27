from gdo.base.Cache import Cache
from gdo.base.IPC import IPC
from gdo.core.GDO_User import GDO_User
from gdo.core.GDO_UserSetting import GDO_UserSetting
from gdo.core.GDT_Bool import GDT_Bool
from gdo.payment.GDO_Order import GDO_Order
from gdo.payment.PaymentModule import PaymentModule
from gdo.ui.GDT_Error import GDT_Error
from gdo.ui.GDT_Success import GDT_Success


class module_payment_admin(PaymentModule):
    """Role-restricted checkout without external settlement."""

    def gdo_dependencies(self):
        return ['payment']

    def gdo_module_config(self):
        return [GDT_Bool('paymentadmin_allow_staff').not_null().initial('0')]

    def can_approve(self, user):
        return user.is_admin() or (self.get_config_value('paymentadmin_allow_staff') and user.is_staff())

    def is_configured(self):
        return bool(self.can_approve(GDO_User.current()))

    async def start_payment(self, order):
        user = GDO_User.current()
        if not self.can_approve(user):
            return GDT_Error().text('err_paymentadmin_permission')
        try:
            order = GDO_Order.for_user(order.gdo_val('order_token'), user)
            await order.complete('admin-' + order.gdo_val('order_token'), processor=self.get_name)
            if order.gdo_val('order_status') == 'needs_review':
                return GDT_Error().text('err_payment_needs_review')
        except ValueError:
            return GDT_Error().text('err_payment_order')
        settings = GDO_UserSetting.load_for_user(user)
        Cache.update_for(user)
        if 'credits' in settings:
            IPC.send('base.ipc_uset', (user.get_id(), 'credits', settings['credits']))
        return GDT_Success().text('msg_payment_complete')
